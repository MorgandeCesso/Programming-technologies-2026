import os

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from ai.tools import get_case, search_rules

load_dotenv()

model = ChatOpenAI(
    model=os.getenv("MODEL_NAME", "qwen2.5-3b-instruct"),
    base_url=os.getenv("BASE_URL", "http://127.0.0.1:7000/v1"),
    api_key=os.getenv("MODEL_TOKEN") or "local",
    timeout=120,
    max_retries=0,
    temperature=0,
)

agent = create_agent(
    model,
    tools=[get_case, search_rules],
    system_prompt="""Ты помогаешь модератору ГИС Норильска проверять обращения жителей.
    Для сведений о конкретной заявке используй get_case.
    Для правил и категорий используй search_rules с русскими ключевыми словами.
    Отвечай кратко по-русски по результатам инструментов. Если данных нет, сообщи об этом.
    Решения принимает модератор.""",
)


def ask_agent(message: str) -> dict:
    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 10},
    )
    messages = result["messages"]
    tools = [msg.name for msg in messages if msg.type == "tool"]
    return {"answer": messages[-1].text, "tools": tools}
