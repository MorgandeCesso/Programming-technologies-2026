import json
import os
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI


load_dotenv()

ROOT = Path(__file__).resolve().parent

TARIFFS = [
    {"row": "Т-1", "code": "ХВ", "name": "Холодная вода", "price": "54.70", "unit": "м³"},
    {"row": "Т-2", "code": "ГВ", "name": "Горячая вода", "price": "186.40", "unit": "м³"},
    {"row": "Т-3", "code": "ЭЭ", "name": "Электричество", "price": "6.15", "unit": "кВт·ч"},
    {"row": "Т-4", "code": "ОТ", "name": "Отопление", "price": "2450.00", "unit": "Гкал"},
    {"row": "Т-5", "code": "ИН", "name": "Интернет", "price": "350.00", "unit": "месяц"},
]

RULE_FILES = ("srok.txt", "penya.txt", "ne-vhodit.txt")


def _dump(payload):
    return json.dumps(payload, ensure_ascii=False)


def _load_rules():
    rules = {}
    for name in RULE_FILES:
        rules[name] = (ROOT / "rules" / name).read_text(encoding="utf-8").strip()
    return rules


RULES = _load_rules()


def _words(text):
    raw = text.lower().replace("ё", "е")
    words = []
    token = []
    for char in raw:
        if char.isalpha():
            token.append(char)
            continue
        if token:
            word = "".join(token)
            if len(word) >= 4:
                words.append(word)
            token = []
    if token:
        word = "".join(token)
        if len(word) >= 4:
            words.append(word)
    return words


@tool
def tariff(service_code: str) -> str:
    """Найти тариф по точному коду услуги: ХВ, ГВ, ЭЭ, ОТ, ИН.

    ХВ — холодная вода, ГВ — горячая вода, ЭЭ — электричество,
    ОТ — отопление, ИН — интернет. Название вместо кода не подходит.
    """
    code = service_code.strip().upper()
    if not code:
        return _dump({"status": "not_found", "service_code": service_code})
    for row in TARIFFS:
        if row["code"] == code:
            return _dump({"status": "ok", "tariff": row})
    return _dump({"status": "not_found", "service_code": code})


@tool
def search_rules(query: str) -> str:
    """Ищет фрагменты правил начисления: срок оплаты, пеня, что не входит в квитанцию.

    Вызывай, когда ответ зависит от текста правил, а не от строки тарифа и не от умножения.
    """
    text = query.strip()
    if not text:
        return _dump({"status": "not_found", "query": query})
    needles = _words(text)
    if not needles:
        return _dump({"status": "not_found", "query": text})
    hits = []
    for name, body in RULES.items():
        haystack = body.lower().replace("ё", "е")
        if any(word in haystack for word in needles):
            hits.append({"file": name, "text": body})
    if not hits:
        return _dump({"status": "not_found", "query": text})
    return _dump({"status": "ok", "hits": hits[:3]})


@tool
def charge(price: float, quantity: float) -> str:
    """Считает сумму услуги: цена за единицу умножается на количество.

    Цену возьми из ответа tariff, если пользователь сам её не назвал.
    Количество бери только из вопроса. Нулевые и отрицательные значения не считает.
    """
    if price <= 0 or quantity <= 0:
        return _dump({
            "status": "invalid_arguments",
            "price": price,
            "quantity": quantity,
        })
    price_dec = Decimal(str(price)).quantize(Decimal("0.01"))
    quantity_dec = Decimal(str(quantity))
    amount = (price_dec * quantity_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if quantity_dec == quantity_dec.to_integral():
        quantity_text = str(quantity_dec.to_integral())
    else:
        quantity_text = f"{quantity_dec.quantize(Decimal('0.01'))}"
    return _dump({
        "status": "ok",
        "price": f"{price_dec}",
        "quantity": quantity_text,
        "amount": f"{amount}",
    })


TOOLS = [tariff, search_rules, charge]

INSTRUCTIONS = """
Отвечай по тарифам общежития и правилам начисления.
Коды услуг: ХВ — холодная вода, ГВ — горячая вода, ЭЭ — электричество,
ОТ — отопление, ИН — интернет. В tariff передавай код, а не название.
Если пользователь не назвал услугу, уточни её и не вызывай инструменты.
Цену бери из tariff. Если спрашивают сумму и количество уже известно,
после тарифа вызови charge. Если количества нет, верни тариф и не считай сумму.
Срок оплаты, пеню и состав квитанции бери только из search_rules.
Сумму пени не вычисляй: в правилах нет ключевой ставки.
В ответе укажи номер строки тарифа и имя файла, если они были в результате.
Если источник не дал данных, сообщи подтверждённую часть и назови, чего не хватает.
Не придумывай цену, срок и сумму.
"""


def build_model():
    return ChatOpenAI(
        model=os.environ["LMSTUDIO_MODEL"],
        base_url=os.environ["LMSTUDIO_BASE_URL"],
        api_key=os.environ["LMSTUDIO_API_KEY"],
        timeout=120.0,
        temperature=0.2,
        max_retries=0,
        use_responses_api=False,
    )


def build_agent():
    return create_agent(build_model(), TOOLS, system_prompt=INSTRUCTIONS)


def _message_text(message):
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                parts.append(block.get("text") or "")
        return "".join(parts)
    return ""


def final_text(messages):
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = _message_text(message).strip()
        if text:
            return text
    return ""


def tool_log(messages):
    observed = {}
    for message in messages:
        if getattr(message, "type", "") == "tool":
            observed[message.tool_call_id] = message.content
    calls = []
    for message in messages:
        if getattr(message, "type", "") != "ai":
            continue
        for call in message.tool_calls or []:
            raw = observed.get(call["id"], "")
            status = None
            try:
                payload = json.loads(raw) if isinstance(raw, str) else raw
            except json.JSONDecodeError:
                payload = raw
            if isinstance(payload, dict):
                status = payload.get("status")
            calls.append({
                "tool": call["name"],
                "arguments": call["args"],
                "status": status,
                "result": payload,
            })
    return calls


def ask_agent(agent, message):
    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    messages = result["messages"]
    text = final_text(messages)
    return {
        "answer": text,
        "reason": "message" if text else "empty",
        "calls": tool_log(messages),
    }
