from src.agent.workflow import get_agent
from src.config import AGENT_RECURSION_LIMIT

async def run_agent(message: str) -> dict:
    result = await get_agent().ainvoke({"messages": [{"role": "user", "content": message}]}, config={"recursion_limit": AGENT_RECURSION_LIMIT})
    tools_used = []
    for item in result["messages"]:
        if item.type == "tool" and item.name:
            tools_used.append(item.name)
    for item in reversed(result["messages"]):
        if item.type == "ai" and not item.tool_calls:
            answer = item.text.strip()
            if answer:
                return {"answer": answer, "tools_used": tools_used}
    raise ValueError("агент не сформировал итоговый ответ")
