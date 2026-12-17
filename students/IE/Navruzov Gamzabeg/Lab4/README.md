# Лабораторная работа №4 — Интеллектуальный агент на LangChain / LangGraph

Предметная область (по теме ВКР и производственной практики): **модуль распознавания документов DocMind в составе АС «Учёт визитов» (ГИВЦ / ОАУЗ ЗФ ПАО «ГМК «Норильский никель»)**.

## Архитектура проекта

- `main.py` — точка входа FastAPI с `lifespan`: при старте инициализирует таблицы SQLite (`init_db`) и индексирует базу знаний в локальный Qdrant (`index_documents`).
- `config.py` — загрузка настроек из `.env` (`BASE_URL`, `MODEL_NAME`, `MODEL_TOKEN`, `LLM_TIMEOUT`, `AGENT_MODE`, `RECURSION_LIMIT`).
- `db/models.py`, `db/session.py` — SQLAlchemy-модели `DocumentTemplate` (`TPL-PAS-01` .. `TPL-LST-05`) и `RecognizedDocument` (`DOC-2026-001` .. `DOC-2026-007`).
- `vector_db/embedder.py` — разбиение документов на фрагменты, векторизация и локальное хранение в Qdrant (`qdrant/`).
- `assets/docs/` — база знаний по регламенту АС «Учёт визитов», руководству оператора DocMind (коды ошибок `DM-101..DM-404`), выбору локальных моделей (Llama 3.2, LLaVA 7B) и структуре ГИВЦ/ОАУЗ.
- `ai/prompt.py` — системная инструкция агента `SYSTEM_PROMPT`.
- `ai/tools.py` — 4 инструмента `@tool`:
  1. `search_documents` — семантический поиск (RAG) по базе знаний в Qdrant;
  2. `get_document_record` — чтение карточки документа из SQLite по ID или ФИО;
  3. `list_incidents_and_templates` — фильтрация очереди инцидентов и просмотр шаблонов из БД;
  4. `calculate_processing_metrics` — расчёт времени обработки (AS-IS vs TO-BE), экономии и соответствия SLA.
- `ai/agent.py` — две реализации агента:
  - **LangGraph** (`build_langgraph_agent`): явный граф состояний `StateGraph(MessagesState)` с узлами `agent`, `tools` (`ToolNode`) и условным маршрутом `_route_after_model`;
  - **LangChain** (`build_langchain_agent`): сборка через `create_agent`.
- `api/routes.py`, `api/schemas.py` — HTTP API (`POST /agent/ask`, `GET /documents`, `POST /index`, `GET /health`).

## Запуск

1. Убедитесь, что запущен локальный сервер модели (например, LM Studio на `http://localhost:1234/v1` с моделью, поддерживающей tool calling, либо Ollama на `http://localhost:11434/v1`), и проверьте настройки в `.env`.
2. Запустите сервер FastAPI из папки `Lab4`:

```powershell
.\.venv\Scripts\uvicorn.exe main:app --reload --port 8000
```

3. Откройте Swagger UI: `http://127.0.0.1:8000/docs`.

## Примеры запросов для проверки маршрутизации агента (`POST /agent/ask`)

1. **Поиск по документам (`search_documents`):**
   `{"message": "Почему в DocMind выбрали Llama 3.2 и LLaVA вместо GPT-4o?"}`
2. **Чтение таблицы БД (`get_document_record`):**
   `{"message": "Какой статус у документа DOC-2026-004 и в какой папке он находится?"}`
3. **Многошаговый маршрут (БД + RAG: `get_document_record` -> `search_documents`):**
   `{"message": "Проверь документ DOC-2026-002: какая там ошибка и что должен сделать оператор по регламенту?"}`
4. **Расчёт без обращения к БД (`calculate_processing_metrics`):**
   `{"message": "Рассчитай экономию времени при обработке 40 паспортов по профилю TPL-PAS-01 по сравнению с AS-IS."}`
5. **Очередь инцидентов (`list_incidents_and_templates`):**
   `{"message": "Покажи все документы со статусом Failed в базе данных."}`
6. **Ответ без инструментов:**
   `{"message": "Привет! Кто ты и какие задачи ты решаешь?"}`

Можно также явно переключать режим агента в теле запроса: `"mode": "langgraph"` или `"mode": "langchain"`.

## Запуск автотестов

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
