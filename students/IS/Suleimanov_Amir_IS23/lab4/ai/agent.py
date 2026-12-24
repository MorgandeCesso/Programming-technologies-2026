from functools import lru_cache

from langchain_core.messages import SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, MODEL_TOKEN


def build_graph(model):
    async def call_model(state: MessagesState):
        messages = [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
        reply = await model.ainvoke(messages)
        return {"messages": [reply]}

    graph = StateGraph(MessagesState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", ToolNode(TOOLS))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


@lru_cache(maxsize=1)
def get_agent():
    model = ChatOpenAI(model=MODEL_NAME, base_url=BASE_URL, api_key=MODEL_TOKEN,
                       timeout=LLM_TIMEOUT, temperature=0, max_retries=0,
                       use_responses_api=False)
    return build_graph(model.bind_tools(TOOLS))


async def ask_agent_async(message: str):
    result = await get_agent().ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    messages = result["messages"]
    answer = messages[-1].text.strip()
    if not answer:
        raise ValueError("Модель вернула пустой ответ")
    return {"answer": answer, "tools": [m.name for m in messages if isinstance(m, ToolMessage)]}
