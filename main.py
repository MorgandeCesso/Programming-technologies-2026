import os
import math
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APIStatusError


def main():
    load_dotenv(Path(__file__).with_name(".env"), override=True)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("В .env не найден OPENAI_API_KEY.")
        return

    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL", "https://openrouter.ai/api/v1"),
        timeout=90.0,
        max_retries=0,
    )
    model = os.getenv("OPENAI_MODEL", "openrouter/free")
    system_prompt = os.getenv("SYSTEM_PROMPT", "Отвечай на русском языке.")
    temperature = None
    history = []

    print("Чат запущен. Команды:")
    print("exit — выход")
    print("/system ТЕКСТ — изменить промпт и очистить историю")
    print("/model ИМЯ — выбрать модель и очистить историю")
    print("/temperature ЧИСЛО — температура от 0 до 2 и очистка истории")
    print("/temperature off — не передавать температуру")
    print("/reset — очистить историю")
    print("/history — показать историю")
    print("/settings — показать настройки без ключа")

    while True:
        try:
            question = input("\nВы: ").strip()
            if not question:
                continue
            if question.lower() == "exit":
                break
            if question == "/reset":
                history.clear()
                print("История очищена.")
                continue
            if question == "/history":
                if not history:
                    print("История пуста.")
                for message in history:
                    print(f"{message['role']}: {message['content']}")
                continue
            if question == "/settings":
                print("Модель:", model)
                print("Температура:", temperature if temperature is not None else "по умолчанию сервиса")
                print("Системный промпт:", system_prompt)
                continue
            command, _, value = question.partition(" ")
            value = value.strip()
            if command == "/system":
                if not value:
                    print("После /system укажи инструкцию.")
                    continue
                system_prompt = value
                history.clear()
                print("Промпт изменён. История очищена.")
                continue
            if command == "/model":
                if not value:
                    print("После /model укажи идентификатор модели.")
                    continue
                model = value
                history.clear()
                print("Модель изменена. История очищена. Доступность проверится при запросе.")
                continue
            if command == "/temperature":
                if value.lower() == "off":
                    temperature = None
                else:
                    try:
                        number = float(value.replace(",", "."))
                    except ValueError:
                        print("Укажи число от 0 до 2 или off.")
                        continue
                    if not math.isfinite(number) or not 0 <= number <= 2:
                        print("Нужно конечное число от 0 до 2.")
                        continue
                    temperature = number
                history.clear()
                print("Температура изменена. История очищена.")
                continue
            if question.startswith("/"):
                print("Неизвестная команда.")
                continue

            # Ограничение применяется ДО отправки, включая текущий вопрос.
            # При полной истории это 3 сообщения пользователя и 3 ассистента.
            dialogue = (history + [{"role": "user", "content": question}])[-6:]
            messages = [{"role": "system", "content": system_prompt}, *dialogue]
            options = {}
            if temperature is not None:
                options["temperature"] = temperature
                # OpenRouter: не выбирать провайдера, игнорирующего параметр.
                if "openrouter.ai" in str(client.base_url):
                    options["extra_body"] = {"provider": {"require_parameters": True}}

            print("Ждём ответ…")
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                max_tokens=2048,
                **options,
            )
            answer = response.choices[0].message.content if response.choices else None
            if not answer:
                print("Пустой текстовый ответ. История не изменена.")
                continue
            print("Модель:", response.model)
            print("Температура:", temperature if temperature is not None else "по умолчанию сервиса")
            print("Бот:", answer)
            history.extend([
                {"role": "user", "content": question},
                {"role": "assistant", "content": answer},
            ])
            history = history[-6:]
        except APIConnectionError:
            print("Ошибка соединения. Проверь доступ к сервису.")
        except APIStatusError as error:
            print("HTTP-код:", error.status_code)
            print("Причина:", str(error).replace(api_key, "[КЛЮЧ СКРЫТ]"))
        except (EOFError, KeyboardInterrupt):
            break
    print("\nДо встречи!")


if __name__ == "__main__":
    main()
