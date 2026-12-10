from typing import Literal

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN

_agent = None


async def ask_agent_async(message: str) -> str:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")

    result = await get_agent().ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    return _final_text(result["messages"])


def get_agent():
    global _agent
    if _agent is None:
        model = ChatOpenAI(
            model=MODEL_NAME,
            base_url=BASE_URL,
            api_key=MODEL_TOKEN or "not-set",
            timeout=LLM_TIMEOUT,
            temperature=0.2,
            max_retries=0,
        )
        _agent = _build_graph(model.bind_tools(TOOLS))
    return _agent


def _build_graph(model):
    async def call_model(state: MessagesState):
        response = await model.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        return {"messages": [response]}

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


def _route_after_model(state: MessagesState) -> Literal["tools", "end"]:
    last = state["messages"][-1]
    if getattr(last, "tool_calls", None):
        return "tools"
    return "end"


def _final_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = _message_text(message).strip()
        if text:
            return text
    return ""


def _message_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return str(content)

    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict):
            parts.append(str(block.get("text") or ""))
        else:
            text = getattr(block, "text", None)
            if text:
                parts.append(str(text))
    return "\n".join(part for part in parts if part)
