from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from ai.prompt import SYSTEM_PROMPT
from ai.tools import TOOLS
from config import BASE_URL, LLM_TIMEOUT, MODEL_NAME, API_KEY

agent = None

async def ask_to_agent(message: str) -> str:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")

    result = await get_agent().ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    return output_text(result["messages"])

def get_agent():
    global agent
    if agent is None:
        llm = ChatOpenAI(
            model_name=MODEL_NAME,
            base_url=BASE_URL,
            api_key=API_KEY,
            timeout=LLM_TIMEOUT,
            temperature=0.2,
            max_retries=0,
        )
        agent = create_agent(llm, tools=TOOLS, system_prompt=SYSTEM_PROMPT)
    return agent

def output_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = message_to_text(message).strip()
        if text:
            return text
    return ""

def message_to_text(message) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""

    parts: list[str] = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part, dict):
            parts.append(str(part.get("text" or "")))
        else:
            text = getattr(part, "text", "")
            if text:
                parts.append(str(text))
    return "\n".join(part)