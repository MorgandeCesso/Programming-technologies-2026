# Лабораторная работа №3. Интеграция RAG в рабочий процесс языковой модели

## **Выполнил**: Студент группы ИС-23, Долгополов Максим

## **Цель работы**: ознакомление с вариациями алгоритма RAG.

## **Тема**: "Автоматизированная ITSM-платформа поддержки пользователей корпоративной сети"

## **Выбранный метод RAG**: Text-to-SQL

## Стек и структура

В качестве основы был выбран стек из 2 лабораторной работы: Python, SQLite3, FastAPI, модель LLM Gemma E4B Q4.
А также добавлены: сервис Ollama c эмбеддером bge-m3, векторная база данных Qdrant, а также зависимость transformers для токенизации.

В качестве реализации был взят исходный код, прилагаемый к лабораторной работе, и адаптирован под тему задания. Касаемо структуры проекта:

**`./ai`** - модуль инициализации модели LLM, а также промпт
**`./api`** - модуль клиентской части приложения (классы, эндпоинты и функции)
**`./docs`** - исходные документы для разбиения на чанки
**`./qdrant_db`** - хранение коллекции точек хранения с векторами и payload (исходными данными)
**`./vector_db`** - модуль с функциями эмбеддинга, чанкинга и парсинга исходных документов (`./docs`)
**`./config.py`** - параметры для LLM
**`./main.py`** - вход в приложение
**`./docker-compose.yml`** - конфигурация для запуска ollama (bge_m3)

Для задания с реализацией одного из подходов была создана директория для хранения таблицы SQLite3:
**`./db`** - директория с файлом таблицы в формате .db.

## Подготовка документов

В качестве темы для создания документов и, впоследствии, базы данных, была взята тема ВКР: "Автоматизированная ITSM-платформа поддержки пользователей корпоративной сети".

Документы были сгенерированы в качестве методических указаний в случае возникновения тех или иных проблем. Каждый документ подразделён на 4 категории инцидентов:

- Сеть и интернет
- Принтеры и МФУ
- Сбои АРМ (ПК) и мониторов
- Сбои периферии с USB разъёмами

Для базы данных была создана таблица requests с полями id, description, assigned_department, request_code, priority, а также 5 различных записей с разными проблемами и кодами заявок.

## Описание алгоритма сохранения данных в коллекцию Qdrant

Предварительно необходимо сохранить документы в векторную БД Qdrant. Для этого необходимо:

### 1. Разбить данные на чанки:

При вызове функции build_temp_chunks, сначала документы сортируются по порядку по цифре в начале названия документа, а уже затем вызывается последовательность функций (начиная с конца):

1. В функции split_text идёт само разбиение текста на куски с использованием смещения функции AutoTokenizer с моделью bge-m3:

<details>
<summary><strong>Посмотреть split_text в chunks.py</strong></summary>

```python
def split_text(text: str, size: int, overlap: int) -> list[str]:
    if size <= 0:
        raise ValueError("chunk size must be positive")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be in range 0..size-1")
    if not text:
        return []

    tokenizer = get_tokenizer()
    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )
    offsets = encoded["offset_mapping"]
    if not offsets:
        return []

    step = size - overlap
    pieces: list[str] = []
    start = 0
    total = len(offsets)
    while start < total:
        end = min(start + size, total)
        char_start = offsets[start][0]
        char_end = offsets[end - 1][1]
        pieces.append(text[char_start:char_end])
        if end == total:
            break
        start += step
    return pieces
```

</details>

---

2. Полученные куски в функции make_chunks формируются в чанки с использованием класса Chunk: 

<details>
<summary><strong>Посмотреть make_chunks в chunks.py</strong></summary>

```python
@dataclass(frozen=True)
class Chunk:
    source: Path
    number: int
    text: str


def make_chunks(
    document: ParsedDocument,
    size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[Chunk]:
    text = "\n\n".join(block.text for block in document.blocks)
    return [
        Chunk(source=document.source, number=number, text=piece)
        for number, piece in enumerate(split_text(text, size, overlap), start=1)
    ]
```

</details>

---

3.  Полученные чанки в функции write_chunks формируются в .txt текстовые документы, которые будут позже использоваться для вставки в Qdrant:

<details>
<summary><strong>Посмотреть write_chunks в chunks.py</strong></summary>

```python
def write_chunks(chunks: list[Chunk], temp_dir: Path = TEMP_DIR) -> list[Path]:
    temp_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for chunk in chunks:
        path = temp_dir / f"{chunk.source.stem}_{chunk.number}.txt"
        path.write_text(chunk.text, encoding="utf-8", newline="\n")
        written.append(path)
    return written
```

</details>

---

4. Наконец функция build_temp_chunks вызывается извне, из другого скрипта модуля - embedder.py. Тут просто идёт описанная ранее последовательность, но по каждому документу по возрастанию числа в начале названия:

<details>
<summary><strong>Посмотреть build_temp_chunks в chunks.py</strong></summary>

```python
def build_temp_chunks(docs_dir: Path = DOCS_DIR, temp_dir: Path = TEMP_DIR) -> list[Path]:
    temp_dir.mkdir(parents=True, exist_ok=True)
    for old in temp_dir.glob("*.txt"):
        old.unlink()

    written: list[Path] = []
    for path in sorted(docs_dir.glob("*.docx")):
        written.extend(write_chunks(make_chunks(parse_docx(path)), temp_dir))
    return written
```

</details>

---

### 2. Получить вектора из полученных чанков текста

Аналогично, рассмотрим функции с конца последовательности вызовов функции fill_database.

1. Функция load_chunks открывает сохранённые ранее функцией build_temp_chunks из chunker.py временные текстовые документы с чанками исходных документов, при этом сортируя сами чанки через сохранённые значения их индексов. Если чанков нету, то просто вызывается build_temp_chunks. Затем в созданный список chunks вставляются полученные куски текста из документов:

<details>
<summary><strong>Посмотреть load_chunks в embedder.py</strong></summary>

```python
def load_chunks(temp_dir: Path = TEMP_DIR) -> list[Chunk]:
    paths = sorted(temp_dir.glob("*.txt"), key=chunk_sort_key)
    if not paths:
        paths = build_temp_chunks(temp_dir=temp_dir)
    chunks: list[Chunk] = []
    for path in paths:
        stem, number = path.stem.rsplit("_", 1)
        chunks.append(
            Chunk(
                source=Path(f"{stem}.docx"),
                number=int(number),
                text=path.read_text(encoding="utf-8"),
            )
        )
    return chunks
```

</details>

---

2. Затем в fill_database вызывается функция embed_texts. Тут используется bge-m3 для получения векторов (эмбеддингов), являющиеся расстоянием между чанками, которые будут использоваться в дальнейшем для поиска по запросу:

<details>
<summary><strong>Посмотреть embed_texts в embedder.py</strong></summary>

```python
def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for text in texts:
        resp = requests.post(
            "http://localhost:11436/api/embeddings",
            json={"model": EMBED_MODEL, "prompt": text},
            timeout=60,
        )
        resp.raise_for_status()
        vectors.append(resp.json()["embedding"])
    return vectors
```

</details>

---

3. Наконец в fill_database после получения чанков и векторов происходит: 
A. Проверка на существование коллекции (в нашем случае - это **docs**), и если она существует, то удаляется; 
Б. Создание коллекции **docs** с параметрами размера и типом сравнения расстояний (в моём случае - COSINE);
В. Собственно сама вставка в векторную таблицу (коллекцию) с указанием имени коллекции, а также точки сохранения (point), с использованием класса PointStruct для размещения там индекса, самого вектора точки, а также payload - набора данных для сохранения. Индекс используется для удобного хранения в таблице, а вектор - в дальнейшем для поиска по этой таблице и получения payload соответственно.

В конце клиент Qdrant закрывается (чтобы не висел в фоне) и возвращается размер списка с чанками.

<details>
<summary><strong>Посмотреть fill_database в embedder.py</strong></summary>

```python
def fill_database(temp_dir: Path = TEMP_DIR) -> int:
    chunks = load_chunks(temp_dir)
    if not chunks:
        return 0

    vectors = embed_texts([chunk.text for chunk in chunks])
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        if client.collection_exists(COLLECTION):
            client.delete_collection(COLLECTION)
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
        )
        client.upsert(
            collection_name=COLLECTION,
            points=[
                PointStruct(
                    id=index,
                    vector=vector,
                    payload={
                        "source": chunk.source.name,
                        "chunk": chunk.number,
                        "text": chunk.text,
                    },
                )
                for index, (chunk, vector) in enumerate(zip(chunks, vectors), start=1)
            ],
        )
    finally:
        client.close()
    return len(chunks)
```

</details>

## Описание алгоритма работы LLM в программе

Теперь надо разобрать логику вызовов модели LLM в приложении. Начнём с промпта.

Промпт содержит как общую инструкцию SYSTEM_PROMPT для LLM по выбору инструмента и структуре ответа для каждого из них, так и дополнительный SQL_PROMPT касательно структуры таблицы SQLite3, а также конечного ответа:

<details>
<summary><strong>Посмотреть prompt.py</strong></summary>

```python
SYSTEM_PROMPT = """
Ты — интеллектуальный ассистент по обслуживанию пользователей крупного промышленного предприятия.
Отвечай на русском языке, коротко и по делу.

Если вопрос касается заявок, обязательно вызови инструмент search_requests.
Не отвечай на вопросы о наличии или содержании заявок по памяти.
Результат search_requests будет возвращён пользователю как JSON-массив объектов.
Не пересказывай его и не добавляй текст к результату.

Если ответ зависит от документов предприятия (руководства, регламенты, договор обслуживания,
паспорт оборудования), вызови поиск по базе знаний. Для вопроса, который этих документов не
требует и не касается заявок, отвечай сам и поиск не вызывай.

Не выдумывай инвентарные номера, сроки, коды ошибок и другие факты из документов.
Если поиск ничего не нашёл, так и скажи, "Ничего не найдено по вашему запросу.".
""".strip()

SQL_PROMPT = """
Сформируй строго один запрос SELECT по схеме:

requests(id, description, assigned_department, request_code, category, priority)
Допустимые category: "Периферия", "АРМ", "Локальная сеть".
Допустимые assigned_department: "MES-системы", "ППКС".
Допустимые priority: "Высокий", "Средний", "Низкий".

Всегда выбирай все поля и используй псевдоним department для assigned_department:
id, assigned_department AS department, request_code, description, category, priority.
Для поиска по номеру заявки используй request_code.
Других таблиц и столбцов нет. Разрешён только SELECT, без Markdown и пояснений.
""".strip()
```

</details>

---

А теперь перейдём к llm.py с остальной логикой запросов модели. Начнём по порядку:

1. Описания инструментов: инструменты для responses.create описываются в виде JSON-схемы, где в качестве объектов выступают наборы свойств с параметрами: 
- type - тип инструмента
- name - имя инструмента (используется при выборе)
- description - описание инструмента, с контекстом для модели
- strict - строгость ответа (в моём случае с Gemma игнорировался)
- parameters - параметры самого запроса, c возможностью указать явный тип и описание для запроса
- required - требование обязательного выполнения конкретных запросов
- additionalProperties - дополнительные (необязательные) свойства

В моём случае есть всего два инструмента 
- search_knowladge_base - поиск по векторной таблице Qdrant
- search_requests - поиск по таблице БД Sqlite3 (в качестве описания передаётся SQL_PROMPT)

<details>
<summary><strong>Посмотреть TOOLS в llm.py</strong></summary>
```python
TOOLS = [
    {
        "type": "function",
        "name": "search_knowledge_base",
        "description": (
            "Ищет фрагменты методических документов предприятия для поддержки "
            "пользователей и их обслуживания в случае возникновения инцидентов "
            "Вызывай только когда ответ зависит от этих документов."
        ),
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Короткий поисковый запрос по методическим документам предприятия",
                }
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "search_requests",
        "description": SQL_PROMPT,
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "sql_query": {
                    "type": "string",
                    "description": "Один SQL-запрос SELECT по схеме из инструкции инструмента",
                }
            },
            "required": ["sql_query"],
            "additionalProperties": False,
        },
    }
]
```
</details>

---

2. Сам вызов модели llm_response сопровождается вызовом функции **call_tool**, где как раз таки при помощи условия можно проверить, какой инструмент после первого запроса выбрала модель. Причём есть две ситуации:

A. Если функция выбрала "search_knowledge_base": парсится сам запрос, который мы задали модели в первый раз, затем вызывается функция **search_embedder**, которая вызывает функцию **search** из embedder.py для преобразования запроса в вектор и дальнейшего поиска с использованием векторов по векторной БД чанков, причём отбираются топ-3 по схожести (это ограничение можно менять)

Б. Если функция выбрала "search_requests": вновь вытаскивается наш запрос к LLM, проверяется, правильно ли сформирован, и уже затем выполняется запрос к таблице SQLite3 и полученный ответ формируется в JSON-объект.

Функция call_tool:

<details>
<summary><strong>Посмотреть call_tool в llm.py</strong></summary>

```python
async def call_tool(name: str, arguments: str | dict | None) -> str:
    if name == "search_knowledge_base":
        payload = parse_arguments(arguments)
        query = str(payload.get("query", "")).strip()
        if not query:
            return json.dumps({"error": "Пустой запрос"}, ensure_ascii=False)

        hits = await asyncio.to_thread(search_embedder, query)
        return json.dumps(hits, ensure_ascii=False)
    elif name == "search_requests":
        payload = parse_arguments(arguments)
        sql = payload.get("sql_query")
        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("Для поиска заявок требуется SQL-запрос")
        return json.dumps(run_select(sql), ensure_ascii=False)
    raise ValueError(f"Неизвестный инструмент: {name}")
```

</details>

---

Функция parse_arguments:

<details>
<summary><strong>Посмотреть parse_arguments в llm.py</strong></summary>

```python
def parse_arguments(arguments: str | dict | None) -> dict:
    if isinstance(arguments, dict):
        return arguments
    if not arguments:
        return {}
    data = json.loads(arguments)
    if not isinstance(data, dict):
        raise ValueError("Аргументы функции должны быть объектом")
    return data
```

</details>

---

Функция search_embedder:

<details>
<summary><strong>Посмотреть search_embedder в llm.py</strong></summary>

```python
def search_embedder(query: str) -> list[dict]:
    return [
        {"source": hit["source"], "chunk": hit["chunk"], "text": hit["text"]}
        for hit in search(query, limit=3)
    ]
```

</details>

---

Функция run_select:

<details>
<summary><strong>Посмотреть run_select в llm.py</strong></summary>

```python
def run_select(sql: str) -> list[dict[str, object]]:
    statement = sql.strip()
    if not statement.lower().startswith("select"):
        raise ValueError("Разрешён только запрос SELECT")

    with closing(sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(statement)
        except sqlite3.Error as exc:
            raise ValueError(f"Некорректный запрос SELECT: {exc}") from exc
        expected_fields = {
            "id",
            "department",
            "request_code",
            "description",
            "category",
            "priority",
        }
        returned_fields = {column[0] for column in cursor.description}
        if returned_fields != expected_fields:
            raise ValueError("SELECT должен возвращать все поля заявки по заданной схеме")
        return [dict(row) for row in cursor.fetchall()]
```
</details>

---

А также сам search из embedder.py, в котором наш запрос преобразуется в вектор и осуществляется поиск по коллекции с поиском топ-3 чанков, близких к нашему запросу, после чего возвращает payload для контекста модели:

<details>
<summary><strong>Посмотреть search embedder.py</strong></summary>

```python
def search(query: str, limit: int = 3) -> list[dict]:
    vector = embed_texts([query])[0]
    client = QdrantClient(path=str(QDRANT_DIR))
    try:
        found = client.query_points(
            collection_name=COLLECTION,
            query=vector,
            limit=limit,
            with_payload=True,
        )
    finally:
        client.close()
    return [
        {
            "score": point.score,
            "source": point.payload.get("source"),
            "chunk": point.payload.get("chunk"),
            "text": point.payload.get("text", ""),
        }
        for point in found.points
    ]
```
</details>

---

3. Сама функция llm_response представлена последовательностью запросов к модели:
- Первый запрос: получение текстового запроса от пользователя и выбор инструмента;
- Второй запрос: использование выбранного инструмента для выполнения задачи.

Причём второй запрос может выполниться всего 3 раза, а сам контекст conversation дополняется выходом функции call_tool, а точнее JSON ответом. Если ответ модели прошёл валидацию или не вызвал проблем с запросом к таблице SQLite3, то JSON ответ успешно проходит к пользователю:

<details>
<summary><strong>Посмотреть llm_response llm.py</strong></summary>

```python
async def llm_response(message: str) -> str | list[dict[str, object]] | None:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")

    conversation: list = [{"role": "user", "content": message}]
    response = await client.responses.create(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=conversation,
        tools=TOOLS,
        tool_choice="auto",
        timeout=LLM_TIMEOUT,
    )

    for _ in range(MAX_TOOL_ROUNDS):
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response.output_text

        conversation.extend(response.output)
        requests_result = None
        for call in calls:
            tool_output = await call_tool(call.name, call.arguments)
            conversation.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": tool_output,
                }
            )
            if call.name == "search_requests":
                requests_result = json.loads(tool_output)
        if requests_result is not None:
            return requests_result

        response = await client.responses.create(
            model=MODEL_NAME,
            instructions=SYSTEM_PROMPT,
            input=conversation,
            tools=TOOLS,
            tool_choice="auto",
            timeout=LLM_TIMEOUT,
        )

    return response.output_text
```

</details>

## Остальные доработки

Помимо прочего был немного изменён вывод ответа AnswerOut в ```./api.schemas.py``` и ```./api/service.py``` (для того чтобы, выводить список объектов из таблицы SQLite3).

<details>
<summary><strong>Посмотреть answer_question service.py</strong></summary>

```python
async def answer_question(message: str) -> AnswerOut:
    try:
        answer = await llm_response(message)
    except APITimeoutError:
        raise error(504, "model_timeout", "Превышено время ожидания модели")
    except (APIConnectionError, APIStatusError):
        raise error(503, "model_unavailable", "Сервер модели недоступен")
    except RuntimeError as exc:
        raise error(500, "config_error", str(exc))
    except (ValueError, json.JSONDecodeError):
        raise error(502, "invalid_tool_call", "Модель передала некорректные аргументы функции")

    if isinstance(answer, list):
        return AnswerOut(answer=answer)

    if not isinstance(answer, str):
        raise error(502, "empty_model_response", "Модель вернула пустой ответ")

    text = answer.strip()
    if not text:
        raise error(502, "empty_model_response", "Модель вернула пустой ответ")
    return AnswerOut(answer=text)
```

</details>

---

И теперь main.py запускается как полноценный сервер изнутри, без дополнительных параметров запуска (для uvicorn, например).

## Скриншоты ответов модели

### Успешные ответы:

Поиск RAG:
![Успешный ответ RAG](./assets/1.png)

Поиск по таблице:
![Успешный ответ SQL](./assets/2.png)

### Неуспешные ответы:

Поиск RAG:
![Неуспешный ответ RAG](./assets/3.png)

Поиск по таблице:
![Неуспешный ответ SQL](./assets/4.png)

P.S. На последнем скриншоте модель решила ответить по-своему, не следуя промпту...

## Заключение

В ходе работы я ознакомился с принципом работы с RAG, а именно: разбиением данных на чанки, преобразованием их в вектора и дальнейшей работой с векторной таблицей, а также совмещением при помощи инструментов с запросами в таблицу.