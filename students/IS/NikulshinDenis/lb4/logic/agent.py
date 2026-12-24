import json
from functools import lru_cache

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from config import (
    LLM_BASE_URL,
    LLM_API_KEY,
    LLM_MODEL,
    LLM_TIMEOUT
)

from logic.prompts import SYSTEM_PROMPT
from logic.tools import TOOLS


@lru_cache(maxsize=1)
def get_agent():
    model = ChatOpenAI(
        model=LLM_MODEL,
        base_url=LLM_BASE_URL,
        api_key=LLM_API_KEY,
        use_responses_api=True,
        temperature=0,
        timeout=LLM_TIMEOUT,
        max_retries=0,
        max_tokens=4096
    )

    return create_agent(
        model=model,
        tools=TOOLS,
        system_prompt=SYSTEM_PROMPT
    )


def extract_text(message):
    content = message.content

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        return "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        ).strip()

    return ""


def ask_agent(question):
    result = get_agent().invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": question
                }
            ]
        },
        config={"recursion_limit": 15}
    )

    messages = result["messages"]

    tools_used = []
    tool_results = []

    for message in messages:
        if message.type == "tool":
            tools_used.append(message.name)

            try:
                data = json.loads(message.content)
            except (TypeError, ValueError):
                data = message.content

            tool_results.append({
                "name": message.name,
                "result": data
            })

    last_message = messages[-1]

    if (
        last_message.type != "ai"
        or getattr(last_message, "tool_calls", None)
    ):
        raise ValueError("Agent did not finish")

    answer = extract_text(last_message)

    if not answer:
        raise ValueError("Empty agent response")

    return {
        "answer": answer,
        "tools_used": tools_used,
        "tool_results": tool_results
    }