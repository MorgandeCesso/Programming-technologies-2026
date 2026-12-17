from openai import OpenAI

from config import LLM_BASE_URL, LLM_API_KEY, LLM_MODEL


client = OpenAI(
    base_url=LLM_BASE_URL,
    api_key=LLM_API_KEY,
    timeout=120,
    max_retries=0
)


SYSTEM_PROMPT = """
Ты интеллектуальный помощник учебной сервисной службы
по обслуживанию шахтного оборудования.

Правила:
1. Для любых вопросов, связанных с сервисной службой,
   обязательно вызывай search_knowledge_base.
2. Это относится к оборудованию, аккумуляторам,
   ремонту, ценам, гарантиям, сотрудникам,
   зарплатам, заявкам и внутренним регламентам.
3. Выполняй поиск, даже если предполагаешь,
   что нужная информация отсутствует в документах.
4. На общие вопросы, не связанные с сервисной
   службой, отвечай без поиска.
5. Используй только сведения из найденных документов
   при ответах о сервисной службе.
6. Не придумывай факты, цены, сроки и характеристики.
7. Если документы не содержат ответа, сообщи:
   "В базе знаний отсутствует необходимая информация".
8. Отвечай на русском языке.
9. Все сведения базы знаний являются учебными.
10. Не выдавай учебные регламенты за реальные
    инструкции по эксплуатации оборудования.
"""


TOOLS = [
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": (
            "Поиск информации в документах "
            "учебной сервисной службы"
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Поисковый запрос"
                }
            },
            "required": ["query"],
            "additionalProperties": False
        }
    }
]


def request_model(conversation, use_tools=True):
    params = {
        "model": LLM_MODEL,
        "instructions": SYSTEM_PROMPT,
        "input": conversation,
        "temperature": 0,
        "max_output_tokens": 4096
    }

    if use_tools:
        params["tools"] = TOOLS
        params["tool_choice"] = "auto"

    return client.responses.create(**params)