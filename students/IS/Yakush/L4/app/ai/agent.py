import httpx
import openai
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.errors import GraphRecursionError

from app import config
from app.ai.prompt import SYSTEM_PROMPT
from app.ai.tools import TOOLS
from app.errors import AgentError, AgentLoop, LLMTimeout, LLMUnavailable


def build_model() -> ChatOpenAI:
    return ChatOpenAI(
        model=config.LLM_MODEL,
        base_url=config.LLM_BASE_URL,
        api_key=config.LLM_API_KEY or "not-set",
        timeout=config.LLM_TIMEOUT,
        temperature=config.LLM_TEMPERATURE,
        max_retries=0,
    )


def build_agent(model=None):
    return create_agent(model or build_model(), TOOLS, system_prompt=SYSTEM_PROMPT)


_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent()
    return _agent


def set_agent(agent) -> None:
    global _agent
    _agent = agent


def _message_text(message) -> str:
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
    return "".join(parts)


def final_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = _message_text(message).strip()
        if text:
            return text
    return ""


def tool_calls(messages) -> list[dict]:
    calls = []
    for message in messages:
        if getattr(message, "type", "") != "ai":
            continue
        for call in getattr(message, "tool_calls", None) or []:
            calls.append({"name": call["name"], "args": call["args"]})
    return calls


async def ask(message: str) -> dict:
    try:
        result = await get_agent().ainvoke(
            {"messages": [{"role": "user", "content": message}]},
            config={"recursion_limit": config.RECURSION_LIMIT},
        )
    except GraphRecursionError as error:
        raise AgentLoop("Агент не уложился в лимит шагов") from error
    except (openai.APITimeoutError, httpx.TimeoutException) as error:
        raise LLMTimeout("Модель не ответила вовремя") from error
    except (openai.APIConnectionError, httpx.ConnectError) as error:
        raise LLMUnavailable("Сервер модели недоступен") from error
    except openai.OpenAIError as error:
        raise AgentError(f"Ошибка модели: {error}") from error
    messages = result["messages"]
    answer = final_text(messages)
    if not answer:
        raise AgentError("Модель вернула пустой ответ")
    return {"answer": answer, "tools": tool_calls(messages)}
