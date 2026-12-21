from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from config import DB_PATH
from db.models import Base, ProcessedDocument

DB_PATH.parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

SEED_DOCUMENTS = [
    {
        "doc_code": "DOC-201",
        "full_name": "Ахметов Ерлан Серикович",
        "citizenship": "Казахстан",
        "doc_type": "Паспорт иностранного гражданина",
        "doc_number": "N11849201",
        "template_name": "foreign_passport_kz",
        "recognition_mode": "ocr_llama",
        "issue_date": "2022-05-14",
        "expiry_date": "2032-05-14",
        "status": "exported",
        "operator_name": "Соколова Е.А.",
        "shift_date": "2026-12-20",
        "notes": "Проверено оператором, успешно отправлено JSON POST в АС «Учёт визитов»",
    },
    {
        "doc_code": "DOC-202",
        "full_name": "Каримов Бахтиёр Рустамович",
        "citizenship": "Узбекистан",
        "doc_type": "Паспорт иностранного гражданина",
        "doc_number": "FA4928173",
        "template_name": "foreign_passport_uz",
        "recognition_mode": "vision_llava",
        "issue_date": "2023-03-10",
        "expiry_date": "2033-03-10",
        "status": "pending_verification",
        "operator_name": "Соколова Е.А.",
        "shift_date": "2026-12-21",
        "notes": "Обработано через LLaVA из-за наложения штампа КПП, ожидает ручной верификации",
    },
    {
        "doc_code": "DOC-203",
        "full_name": "Петрович Марко",
        "citizenship": "Сербия",
        "doc_type": "Паспорт иностранного гражданина",
        "doc_number": "014882910",
        "template_name": "foreign_passport_eu",
        "recognition_mode": "ocr_llama",
        "issue_date": "2016-11-10",
        "expiry_date": "2026-11-10",
        "status": "verified",
        "operator_name": "Морозов И.В.",
        "shift_date": "2026-12-21",
        "notes": "Поля сверены по скану, требует проверки срока действия перед экспортом в 1С",
    },
    {
        "doc_code": "DOC-204",
        "full_name": "Рахимов Фаррух Алишерович",
        "citizenship": "Таджикистан",
        "doc_type": "Миграционная карта",
        "doc_number": "7726 441092",
        "template_name": "migration_card",
        "recognition_mode": "vision_llava",
        "issue_date": "2026-12-01",
        "expiry_date": "2027-03-01",
        "status": "incident",
        "operator_name": "Морозов И.В.",
        "shift_date": "2026-12-21",
        "notes": "Сильный перекос и обрезан нижний край скана, Watchdog переместил файл в директорию инцидентов",
    },
    {
        "doc_code": "DOC-205",
        "full_name": "Коваленко Дмитрий Александрович",
        "citizenship": "Беларусь",
        "doc_type": "Паспорт иностранного гражданина",
        "doc_number": "MP3847291",
        "template_name": "foreign_passport_by",
        "recognition_mode": "ocr_llama",
        "issue_date": "2017-01-10",
        "expiry_date": "2027-01-10",
        "status": "verified",
        "operator_name": "Соколова Е.А.",
        "shift_date": "2026-12-21",
        "notes": "Верифицировано оператором, готово к проверке перед экспортом в АС «Учёт визитов»",
    },
    {
        "doc_code": "DOC-206",
        "full_name": "Чжан Вэй",
        "citizenship": "Китай",
        "doc_type": "Деловая виза",
        "doc_number": "RU9920184",
        "template_name": "business_visa",
        "recognition_mode": "vision_llava",
        "issue_date": "2026-09-01",
        "expiry_date": "2027-08-31",
        "status": "verified",
        "operator_name": "Морозов И.В.",
        "shift_date": "2026-12-20",
        "notes": "Верифицировано, ожидает пакетной отправки JSON",
    },
]


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        exists = db.scalar(select(ProcessedDocument.id).limit(1))
        if exists is None:
            for item in SEED_DOCUMENTS:
                db.add(ProcessedDocument(**item))
            db.commit()
    finally:
        db.close()
