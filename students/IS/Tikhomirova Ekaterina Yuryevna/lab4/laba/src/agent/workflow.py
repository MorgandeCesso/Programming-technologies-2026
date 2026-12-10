from functools import lru_cache
from langchain.agents import create_agent
from src.agent.prompts import SYSTEM_PROMPT
from src.clients.llm import create_model
from src.tools import TOOLS

@lru_cache(maxsize=1)
def get_agent():
    return create_agent(model=create_model(), tools=TOOLS, system_prompt=SYSTEM_PROMPT)
