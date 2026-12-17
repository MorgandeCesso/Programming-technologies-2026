import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import config


def _load(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def render_classifier() -> str:
    data = _load(config.CLASSIFIER_PATH)
    causes = {item["code"]: item["name"] for item in data["causes"]}
    lines = ["# Классификатор закрытия заявок", ""]
    lines.append(
        "Устройство описывается цепочкой: тип оборудования, элемент, неисправность, причина. "
        "Для каждой неисправности допустим только свой набор причин."
    )
    lines.append("")
    lines.append("## Причины")
    lines.append("")
    for code, name in causes.items():
        lines.append(f"- {name} (код {code})")
    for equipment in data["equipment_types"]:
        lines.append("")
        lines.append(f"## Тип оборудования: {equipment['name']} (код {equipment['code']})")
        for element in equipment["elements"]:
            lines.append("")
            lines.append(f"### Элемент: {element['name']} (код {element['code']})")
            for fault in element["faults"]:
                names = ", ".join(f"{causes[code]} ({code})" for code in fault["causes"])
                lines.append(
                    f"- Неисправность «{fault['name']}» (код {fault['code']}). Допустимые причины: {names}."
                )
    return "\n".join(lines) + "\n"


def render_rules() -> str:
    data = _load(config.RULES_PATH)
    lines = ["# Правила диагностики", ""]
    lines.append(
        "Каждое правило даёт гипотезу о причине события. Оценка гипотезы равна базовой оценке "
        "плюс надбавки за подтверждающие факты, но не больше 1.0."
    )
    for rule in data["rules"]:
        lines.append("")
        lines.append(f"## Правило {rule['id']}: {rule['title']}")
        lines.append(f"- Вердикт: {rule['verdict']}")
        lines.append(f"- Базовая оценка: {rule['base_score']}")
        lines.append(f"- Обязательные факты: {', '.join(rule['require_all'])}")
        if rule.get("exclude_if"):
            lines.append(f"- Правило не применяется, если есть факт: {', '.join(rule['exclude_if'])}")
        if rule.get("boost_if"):
            boosts = ", ".join(f"{fact} (+{value})" for fact, value in rule["boost_if"].items())
            lines.append(f"- Надбавки за факты: {boosts}")
        if rule.get("code"):
            lines.append(f"- Код в классификаторе: {rule['code']}")
        if rule.get("checks"):
            lines.append("- Проверки: " + "; ".join(rule["checks"]))
        elif rule["verdict"] == "normal":
            lines.append(f"- Рекомендация: {rule['advice']}")
        if rule.get("forecast"):
            lines.append(f"- Прогноз: {rule['forecast']}")
    return "\n".join(lines) + "\n"


def render_dictionary() -> str:
    data = _load(config.DICTIONARY_PATH)
    roles = {
        "equipment_type": "тип оборудования",
        "element": "элемент",
        "fault": "неисправность",
        "cause": "причина",
        "action": "действие",
    }
    lines = ["# Справочник терминов из описаний работ", ""]
    lines.append(
        "Слова и словосочетания, которыми в описаниях работ называют коды классификатора. "
        "По ним система разбирает свободный текст заявки."
    )
    for role, codes in data["terms"].items():
        lines.append("")
        lines.append(f"## Роль: {roles.get(role, role)}")
        for code, words in codes.items():
            lines.append(f"- код {code}: {', '.join(words)}")
    return "\n".join(lines) + "\n"


def main() -> None:
    config.SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    files = {
        "classifier.md": render_classifier(),
        "rules.md": render_rules(),
        "dictionary.md": render_dictionary(),
    }
    for name, text in files.items():
        (config.SOURCE_DIR / name).write_text(text, encoding="utf-8")
        print(name, len(text))


if __name__ == "__main__":
    main()
