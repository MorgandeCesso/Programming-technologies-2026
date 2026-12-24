import json
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN

_compiled_graph = None


def _call_signature(call: dict) -> tuple[str, str]:
    name = call.get("name", "")
    args = json.dumps(call.get("args", {}), sort_keys=True, ensure_ascii=False)
    return (name, args)


def _build_graph():
    base_model = ChatOpenAI(
        model=MODEL_NAME,
        base_url=BASE_URL,
        api_key=MODEL_TOKEN or "lm-studio",
        timeout=LLM_TIMEOUT,
        temperature=0.2,
        max_retries=0,
        use_responses_api=True,
    )
    model_with_tools = base_model.bind_tools(TOOLS)

    async def call_model(state: MessagesState):
        response = await model_with_tools.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        calls = getattr(response, "tool_calls", None) or []
        if calls:
            print(">>> TOOL CALLS:", [(c["name"], c["args"]) for c in calls], flush=True)
        else:
            print(">>> FINAL ANSWER:", _message_text(response)[:200], flush=True)
        return {"messages": [response]}

    async def finalize_answer(state: MessagesState):
        """Защита от зацикливания: запрашивает финальный ответ без доступа к инструментам."""
        user_question = ""
        tool_notes = []
        for msg in state["messages"]:
            msg_type = getattr(msg, "type", "")
            if msg_type == "human" and not user_question:
                user_question = _message_text(msg)
            elif msg_type == "tool":
                tool_notes.append(f"[{getattr(msg, 'name', 'tool')}]: {_message_text(msg)}")

        context_block = "\n".join(tool_notes) if tool_notes else "Данных из инструментов нет."
        prompt = (
            f"Вопрос пользователя: {user_question}\n\n"
            f"Уже полученные результаты инструментов:\n{context_block}\n\n"
            "Сформируй краткий и точный финальный ответ на русском языке. "
            "Если вопрос общий и не относится к DocMind — ответь на него напрямую своими знаниями."
        )
        response = await base_model.ainvoke([HumanMessage(content=prompt)])
        print(">>> FINALIZE (LOOP GUARD):", _message_text(response)[:200], flush=True)
        return {"messages": [response]}

    def route_after_model(state: MessagesState) -> Literal["tools", "finalize", "end"]:
        messages = state["messages"]
        last = messages[-1]
        current_calls = getattr(last, "tool_calls", None) or []
        if not current_calls:
            return "end"

        # Собираем все предыдущие вызовы инструментов в текущем прогоне
        seen: set[tuple[str, str]] = set()
        tool_turns = 0
        for msg in messages[:-1]:
            if getattr(msg, "type", "") == "ai" and getattr(msg, "tool_calls", None):
                tool_turns += 1
                for prev_call in msg.tool_calls:
                    seen.add(_call_signature(prev_call))

        # Если модель повторяет уже сделанный вызов или сделала слишком много шагов — выходим в finalize
        if tool_turns >= 6 or any(_call_signature(c) in seen for c in current_calls):
            print(">>> LOOP DETECTED -> ROUTING TO FINALIZE", flush=True)
            return "finalize"

        return "tools"

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_node("finalize", finalize_answer)

    graph.add_edge(START, "agent")
    graph.add_conditional_edges(
        "agent",
        route_after_model,
        {"tools": "tools", "finalize": "finalize", "end": END},
    )
    graph.add_edge("tools", "agent")
    graph.add_edge("finalize", END)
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
        if getattr(message, "type", "") == "tool":
            name = getattr(message, "name", None)
            if name:
                used.append(name)
    return used
