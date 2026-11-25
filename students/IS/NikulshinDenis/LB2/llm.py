import json

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from pydantic import ValidationError

from config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_TIMEOUT
from schemas import Extraction

SYSTEM_PROMPT = """Ты извлекаешь данные из сообщений об осмотре помещений (аудиторий, кабинетов, коридоров).
Верни ТОЛЬКО JSON-объект ровно с шестью ключами:

- "category": одна из категорий:
    "lighting" - освещение: лампы, светильники, выключатели, темно в помещении;
    "furniture" - мебель: столы, стулья, шкафы, парты, доски;
    "finishing" - отделка: стены, краска, обои, потолок, пол, плитка;
    "other" - всё остальное: шум, запах, температура, духота, протечки, уборка, техника и т.п.,
              а также если категорию нельзя определить однозначно.
  Выбирай "lighting", "furniture" или "finishing" ТОЛЬКО если в сообщении прямо упомянуты
  освещение, мебель или отделка. Во всех остальных случаях выбирай "other".
- "summary": одна фраза: где (с кодом помещения, если он есть) + какой объект + что с ним.
- "room_code": код помещения, ТОЛЬКО если он явно написан в сообщении (например "A-205"), иначе null.
  Если помещение названо только словами ("коридор", "кабинет на втором этаже"), room_code = null.
- "observed_object": ТОЛЬКО название объекта, без его состояния (например "лампы", "стол", "краска на стене").
  Если конкретного объекта нет, null.
- "condition_text": ТОЛЬКО что случилось с объектом, словами из сообщения (например "не горят", "отломана ножка").
  Если состояние не названо, null.
- "details": всё остальное полезное из сообщения: точное место внутри помещения ("над доской", "возле окна"),
  последствия ("очень темно", "мешает заниматься"), время. Если такого нет, null.

Правила:
- Ничего не придумывай. Если информации нет в сообщении, ставь null.
- Числа, даты и время переписывай как в тексте, ничего не пересчитывай.
- Все текстовые значения пиши на русском языке.
- Не добавляй других ключей, пояснений и markdown-разметки.

Примеры:

Сообщение: "В кабинете C-014 у окна шатается стул, на нём уже нельзя сидеть."
Ответ: {"category": "furniture", "summary": "В кабинете C-014 шатается стул", "room_code": "C-014",
"observed_object": "стул", "condition_text": "шатается", "details": "у окна, на нём нельзя сидеть"}

Сообщение: "В холле у входа мигает светильник."
Ответ: {"category": "lighting", "summary": "В холле мигает светильник", "room_code": null,
"observed_object": "светильник", "condition_text": "мигает", "details": "у входа"}

Сообщение: "В аудитории B-110 сильно пахнет гарью."
Ответ: {"category": "other", "summary": "В аудитории B-110 пахнет гарью", "room_code": "B-110",
"observed_object": null, "condition_text": "сильно пахнет гарью", "details": null}"""

# Клиент без повторных попыток и с ограниченным временем ожидания
client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY, timeout=LLM_TIMEOUT, max_retries=0)


class LLMError(Exception):
    status_code = 500
    code = "llm_error"


class LLMUnavailable(LLMError):
    status_code = 503
    code = "llm_unavailable"


class LLMTimeout(LLMError):
    status_code = 504
    code = "llm_timeout"


class LLMInvalidResponse(LLMError):
    status_code = 502
    code = "llm_invalid_response"


def call_model(message: str) -> str:
    """Отправляет сообщение модели и возвращает её сырой текстовый ответ."""
    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message},
            ],
            temperature=0,
            max_tokens=512,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "observation",
                    "strict": True,
                    "schema": Extraction.model_json_schema(),
                },
            },
        )
    except APITimeoutError as e:  # проверяем раньше APIConnectionError: это его подкласс
        raise LLMTimeout("Модель не ответила за отведённое время") from e
    except APIConnectionError as e:
        raise LLMUnavailable("Сервер модели недоступен") from e
    except APIStatusError as e:
        raise LLMUnavailable(f"Сервер модели вернул ошибку {e.status_code}") from e

    content = response.choices[0].message.content
    if not content:
        raise LLMInvalidResponse("Модель вернула пустой ответ")
    return content


def parse_extraction(raw: str) -> Extraction:
    """Разбирает JSON из ответа модели и проверяет его по схеме."""
    text = raw.strip()
    # Некоторые модели оборачивают JSON в ```json ... ``` - снимаем эту обёртку
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise LLMInvalidResponse("Ответ модели не является корректным JSON") from e

    if not isinstance(data, dict):
        raise LLMInvalidResponse("Ответ модели должен быть JSON-объектом")

    try:
        return Extraction.model_validate(data)
    except ValidationError as e:
        problems = "; ".join(f"{'.'.join(map(str, err['loc'])) or 'объект'}: {err['msg']}" for err in e.errors())
        raise LLMInvalidResponse(f"Ответ модели не соответствует схеме: {problems}") from e


def extract(message: str) -> Extraction:
    return parse_extraction(call_model(message))