from src.agent.workflow import get_agent
from src.config import AGENT_RECURSION_LIMIT
agent = get_agent()
questions = ["покажи последнее измерение датчика TT101", "рассчитай среднее значение последних пяти измерений TT101", "есть ли отклонение у датчика TT101?", "есть ли отклонение у датчика PT101?", "найди в документации правило устаревания измерений"]
for question in questions:
    print("\n" + "=" * 60)
    print("вопрос:", question)
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config={"recursion_limit": AGENT_RECURSION_LIMIT})
    for message in result["messages"]:
        if getattr(message, "tool_calls", None):
            print("\nвызовы инструментов:", message.tool_calls)
        if message.type == "tool":
            print("\nрезультат инструмента:", message.content)
    print("\nответ:", result["messages"][-1].text)
