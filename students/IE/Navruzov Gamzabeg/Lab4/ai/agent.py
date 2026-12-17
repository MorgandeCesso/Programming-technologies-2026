from functools import lru_cache
from typing import Any, Literal

import httpx
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import AGENT_MODE, BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN, RECURSION_LIMIT


def create_llm() -> ChatOpenAI:
    """Создаёт клиент ChatOpenAI для локального OpenAI-совместимого сервера."""
    return ChatOpenAI(
        model=MODEL_NAME,
        base_url=BASE_URL,
        api_key=MODEL_TOKEN or "not-set",
        timeout=LLM_TIMEOUT,
        temperature=0.2,
        max_retries=0,
        http_client=httpx.Client(trust_env=False, timeout=LLM_TIMEOUT),
        http_async_client=httpx.AsyncClient(trust_env=False, timeout=LLM_TIMEOUT),
    )


def build_langchain_agent(llm: BaseChatModel | None = None):
    """Собирает агента средствами LangChain (`create_agent`)."""
    model = llm or create_llm()
    return create_agent(model, TOOLS, system_prompt=SYSTEM_PROMPT)


def build_langgraph_agent(llm: BaseChatModel | None = None):
    """Собирает агента с явным графом состояний LangGraph (`StateGraph`)."""
    base_model = llm or create_llm()
    model_with_tools = base_model.bind_tools(TOOLS)

    async def call_model(state: MessagesState) -> dict[str, list[BaseMessage]]:
        response = await model_with_tools.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        return {"messages": [response]}

    def _route_after_model(state: MessagesState) -> Literal["tools", "end"]:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return "end"

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent",
        _route_after_model,
        {"tools": "tools", "end": END},
    )
    graph.add_edge("tools", "agent")
    return graph.compile()


@lru_cache(maxsize=2)
def get_agent(mode: str = AGENT_MODE):
    normalized = mode.strip().lower()
    if normalized == "langchain":
        return build_langchain_agent()
    if normalized == "langgraph":
        return build_langgraph_agent()
    raise ValueError(f"Неизвестный режим агента: {mode}. Допустимы: langgraph, langchain.")


def _message_text(message: BaseMessage) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
        return "\n".join(part for part in parts if part)
    return str(content)


def _final_text(messages: list[BaseMessage]) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = _message_text(message).strip()
        if text:
            return text
    return ""


def _extract_tool_trace(messages: list[BaseMessage]) -> list[dict[str, Any]]:
    tool_outputs: dict[str, str] = {}
    for msg in messages:
        if getattr(msg, "type", "") == "tool":
            call_id = getattr(msg, "tool_call_id", None)
            if call_id:
                tool_outputs[call_id] = _message_text(msg)

    trace: list[dict[str, Any]] = []
    for msg in messages:
        if getattr(msg, "type", "") != "ai":
            continue
        for call in getattr(msg, "tool_calls", None) or []:
            call_id = call.get("id", "")
            raw_output = tool_outputs.get(call_id, "")
            preview = raw_output[:240] + ("..." if len(raw_output) > 240 else "")
            trace.append(
                {
                    "tool": call.get("name", ""),
                    "args": call.get("args", {}),
                    "result_preview": preview,
                }
            )
    return trace


async def run_agent(
    message: str,
    mode: str | None = None,
    agent_override=None,
) -> dict[str, Any]:
    """Запускает цикл ReAct агента и возвращает итоговый ответ с трассировкой вызовов."""
    selected_mode = (mode or AGENT_MODE).strip().lower()
    agent = agent_override if agent_override is not None else get_agent(selected_mode)

    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": RECURSION_LIMIT},
    )
    messages = result.get("messages", [])
    answer = _final_text(messages)
    tool_calls = _extract_tool_trace(messages)

    return {
        "answer": answer or "Модель не сформировала текстовый ответ.",
        "mode": selected_mode,
        "tool_calls": tool_calls,
        "steps_count": len(messages),
    }
