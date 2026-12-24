from functools import lru_cache
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN


def route_after_model(state: MessagesState):
    # eсли модель запросила инструменты, передаём управление узлу tools
    return "tools" if state["messages"][-1].tool_calls else END


def build_graph(model):
    async def call_model(state: MessagesState):
        response = await model.ainvoke(
            [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        )
        return {"messages": [response]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route_after_model, ["tools", END])
    graph.add_edge("tools", "agent")
    return graph.compile()


@lru_cache(maxsize=1)
def get_agent():
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")
    model = ChatOpenAI(
        model=MODEL_NAME,
        base_url=BASE_URL,
        api_key=MODEL_TOKEN or "not-set",
        timeout=LLM_TIMEOUT,
        temperature=0,
        max_retries=0,
    )
    return build_graph(model.bind_tools(TOOLS))


async def ask_agent_async(message: str) -> tuple[str, list[str]]:
    result = await get_agent().ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    messages = result["messages"]
    calls = [msg.name for msg in messages if msg.type == "tool"]
    return messages[-1].text.strip(), calls
