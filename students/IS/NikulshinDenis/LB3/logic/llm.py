from openai import OpenAI

from config import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL


client = OpenAI(
    base_url=LLM_BASE_URL,
    api_key=LLM_API_KEY,
    timeout=120,
    max_retries=0
)


def generate_answer(system_prompt, user_prompt):
    response = client.responses.create(
        model=LLM_MODEL,
        instructions=system_prompt,
        input=user_prompt,
        temperature=0,
        max_output_tokens=512
    )

    return response.output_text.strip()