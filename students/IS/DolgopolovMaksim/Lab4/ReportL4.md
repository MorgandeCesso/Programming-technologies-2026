# Лабораторная работа №4. Разработка интеллектуального агента средствами LangChain

## **Выполнил**: Студент группы ИС-23, Долгополов Максим

## **Цель работы**: построение рабочего процесса агента с использованием фреймворка LangChain.

## **Тема**: "Автоматизированная ITSM-платформа поддержки пользователей корпоративной сети"

## Стек и структура

В качестве основы была выбрана лабораторная работа 3, со стекомPython, SQLite3, FastAPI, модель LLM Gemma E4B Q4, Ollama c эмбеддером bge-m3, векторная база данных Qdrant, а также зависимость transformers для токенизации.

Поскольку исходником выступает ЛР 3, то структура абсолютно та же:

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

## Ниже опиcание из прошлой лабораторной работы по структуре и функциям приложения (кроме модуля ./ai/ и базы данных):

<details>
<summary><strong>Описание структуры приложения</strong></summary>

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

</details>

## Изменения в базе данных и алгоритме работы ИИ

### База данных

Для текущей лабораторной работы было решено расширить базу данных по теме ВКР.
Были добавлены основные таблицы:

- users (пользователи корпоративной сети)
- device_list (список устройств каждого пользователя)

А также проведена декомпозиция и нормализация:

- categories (категории компонентов (ПО, локальная сеть, ПК и т.д.))
- priority (приоритеты заявок)
- status (статусы заявок)
- department (отделы)

### Изменение стандартной логики client.responses.create на ChatOpenAI

Ввиду изменения стандартной логики вызова модели на агента, исходный llm.py был полностью переработан в agent.py с новой логикой для langchain. Ниже описание функций и их алгоритма работы.

### 1. Создание агента

Для создания агента в langchain_openai существует функция создания клиента модели - ChatOpenAI. Он имеет аналогичную структуру client.responses.create, но имеет отличные от него функции (например, хранение контекста диалога). Так это выглядит в agent.py:

```python
def get_agent():
    global agent
    if agent is None:
        llm = ChatOpenAI(
            model_name=MODEL_NAME,
            base_url=BASE_URL,
            api_key=API_KEY,
            timeout=LLM_TIMEOUT,
            temperature=0.2,
            max_retries=0,
        )
        agent = create_agent(llm, tools=TOOLS, system_prompt=SYSTEM_PROMPT)
    return agent
```

Через функцию create_agent мы получаем готового агента в переменную agent. Тут передаётся системный промпт и инструменты (по аналогии с instructions в responses.create).

### 2. Запрос к агенту

Сам вызов осуществляется через ask_to_agent, где используется метод invoke, в который и передаётся запрос пользователя к агенту:

```python
async def ask_to_agent(message: str) -> str:
    if not BASE_URL or not MODEL_NAME:
        raise RuntimeError("В .env нужны BASE_URL и MODEL_NAME")

    result = await get_agent().ainvoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 15},
    )
    return output_text(result["messages"])
```

### 3. Отбор ответов агента

В output_text просто проверяется содержимое ответа агента при помощи прохода с конца списка сообщений. Если в сообщении в атрибуте type нету значения ai и в атрибуте tool_calls ничего нету, мы просто пропускаем текущую итерацию. Если же проверки проходят, то мы получаем готовый ответ агента и форматируем через функцию: message_to_text

```python
def output_text(messages) -> str:
    for message in reversed(messages):
        if getattr(message, "type", "") != "ai":
            continue
        if getattr(message, "tool_calls", None):
            continue
        text = message_to_text(message).strip()
        if text:
            return text
    return ""
```

### 4. Извлечение ответов и формирование финального ответа

В функции message_to_text мы вновь извлекаем только содержимое ответа (content), а не иные атрибуты, проверяем, является ли содержимое строкой, если да - возвращаем её. Если же не является строкой и не является списком, возращаем пустую строку. В ином случае создаём пустой список и заполняем его с теми же условиями. На выходе получаем объединённый список ответов агента:

```python
def message_to_text(message) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""

    parts: list[str] = []
    for part in content:
        if isinstance(part, str):
            parts.append(part)
        elif isinstance(part, dict):
            parts.append(str(part.get("text" or "")))
        else:
            text = getattr(part, "text", "")
            if text:
                parts.append(str(text))
    return "\n".join(part)
```

### 5. Инструменты

Инструменты (TOOLS), в отличии от предыдущей работы, берутся не из ручного описания json-схемы с аргументами, а из функций, отмеченных флагом @tool (langchain.tools) в tools.py. Сами инструменты хранятся как список этих самых функций:

```python
TOOLS = [search_knowledge_base, get_database_schema, return_from_database]
```

Среди самих инструментов есть всего 3:

1. Поиск по векторной базе данных. Аналогично ЛР3, здесь просто вызывается функция search из embedder.py с преобразованием запроса в вектор и поиска по векторной БД:

```python
def search_embedder(query: str) -> list[dict]:
    return [
        {"source": hit["source"], "chunk": hit["chunk"], "text": hit["text"]}
        for hit in search(query, limit=3)
    ]

@tool
def search_knowledge_base(query: str) -> str:
    """
    Поиск по базе знаний.
    Возвращает список из 3 наиболее релевантных результатов в формате JSON.
    """
    hits = search_embedder(query)
    return json.dumps(hits, ensure_ascii=False)
```

2. Получение схемы БД. Просто выполняется запрос к схеме БД (не агентом, а просто запросом) и содержимое возвращается к агенту, таким образом получая контекст работы с БД:

```python
@tool
def get_database_schema() -> str:
    """Возвращает схему таблиц базы данных в формате JSON."""
    with sqlite3.connect("./db/itsm.db") as conn:
        rows = conn.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()
    schema = {name: definition for name, definition in rows}
    return json.dumps(schema, ensure_ascii=False)
```

3. Поиск по таблицам через запросы. Получив схему БД, агент вызывает SELECT и JOIN для получения данных по запросу:

```python
@tool
def return_from_database(sql_query: str) -> str:
    """
    Выполняет произвольный SELECT и возвращает результат в формате JSON.
    Используй для JOIN-запросов, поиска пользователей (users), устройств (device_list), 
    заявок (requests), отделов (departments), категорий (category), приоритетов (priority), и статусов (status)
    """
    statement = sql_query.strip()
    if not statement.lower().startswith("select"):
        raise ValueError("Разрешён только запрос SELECT")

    with sqlite3.connect("./db/itsm.db") as conn:
        conn.row_factory = sqlite3.Row
        try:
            cursor = conn.execute(statement)
        except sqlite3.Error as exc:
            raise ValueError(f"Некорректный запрос SELECT: {exc}") from exc
        rows = cursor.fetchall()
        result = [dict(row) for row in rows]
    return json.dumps(result, ensure_ascii=False)
```

## Скриншоты ответов модели

### Успешные ответы:

Поиск по таблице, после получения схемы:
![Успешный ответ SQL](./assets/1.png)

Поиск RAG:
![Успешный ответ RAG](./assets/2.png)

Вызов сразу всех инструментов:
![Успешный ответ](./assets/3.png)

Пример отрицательного ответа (такой заявки нету в системе):
![Неуспешный ответ SQL](./assets/4.png)

## Заключение

В ходе работы я ознакомился с принципом работы агентов в фреймворке langchain, описанием инструментов, а также методами для работы агентов (invoke, create_agent).