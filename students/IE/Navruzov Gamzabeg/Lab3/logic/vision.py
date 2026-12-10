import base64
import io
from pathlib import Path

from openai import AsyncOpenAI
from PIL import Image

from config import LM_STUDIO_API_KEY, LM_STUDIO_BASE_URL, LLM_TIMEOUT, VISION_MODEL

VISION_PROMPT = (
    "Кратко и точно опиши изображение на русском языке для технической базы знаний: "
    "перечисли заголовок, основные блоки, коды ошибок, статусы кнопок и связи между элементами."
)


def _prepare_image_data_url(image_bytes: bytes, max_side: int = 1024) -> str:
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{b64}"


async def describe_image_bytes(image_bytes: bytes, mime_type: str = "image/png") -> str:
    client = AsyncOpenAI(
        base_url=LM_STUDIO_BASE_URL,
        api_key=LM_STUDIO_API_KEY,
        max_retries=0,
    )
    data_url = _prepare_image_data_url(image_bytes)

    response = await client.responses.create(
        model=VISION_MODEL,
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": VISION_PROMPT},
                    {"type": "input_image", "image_url": data_url},
                ],
            }
        ],
        max_output_tokens=400,
        temperature=0.1,
        timeout=LLM_TIMEOUT,
    )
    return (response.output_text or "").strip()


async def describe_image_file(path: Path) -> str:
    print(f"[Vision] Описываю: {path.name} ...", flush=True)
    desc = await describe_image_bytes(path.read_bytes())
    print(f"[Vision] Готово ({len(desc)} симв.): {path.name}", flush=True)
    return desc
