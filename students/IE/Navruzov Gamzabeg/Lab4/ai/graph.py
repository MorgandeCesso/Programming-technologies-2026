from typing import Literal

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN

_compiled_graph = None


def _build_graph():
    model = ChatOpenAI(
        model=MODEL_NAME,
        base_url=BASE_URL,
        api_key=MODEL_TOKEN or "lm-studio",
        timeout=LLM_TIMEOUT,
        temperature=0.2,
        max_retries=0,
        use_responses_api=True,
        output_version="responses/v1",
    ).bind_tools(TOOLS)

    async def call_model(state: MessagesState):
        response = await model.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        return {"messages": [response]}

    def route_after_model(state: MessagesState) -> Literal["tools", "end"]:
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
        route_after_model,
        {"tools": "tools", "end": END},
    )
    graph.add_edge("tools", "agent")
    return graph.compile()


def get_agent():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build_graph()
    return _compiled_graph


def _message_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") in ("text", "output_text"):
                parts.append(block.get("text", ""))
        return "\n".join(parts)
    return str(content)


def extract_final_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = _message_text(message).strip()
        if text:
            return text
    return ""


def extract_used_tools(messages) -> list[str]:
    used = []
    for message in messages:
        if getattr(message, "type", "") == "ai" and getattr(message, "tool_calls", None):
            for call in message.tool_calls:
                name = call.get("name")
                if name:
                    used.append(name)
    return used
