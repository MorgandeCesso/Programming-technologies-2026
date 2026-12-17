from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL
from db.models import Base, DocumentTemplate, RecognizedDocument

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


SEED_TEMPLATES = [
    DocumentTemplate(
        code="TPL-PAS-01",
        doc_type="Паспорт иностранного гражданина",
        required_fields="ФИО (кириллица/латиница), Серия/Номер, Дата рождения, Дата выдачи, Срок действия, Гражданство, MRZ",
        validation_rule="Серия/Номер: ^[A-Z0-9]{6,12}$; проверка контрольной суммы MRZ",
        analysis_mode="OCR + Llama 3.2 (при сбое MRZ -> LLaVA 7B)",
        as_is_minutes=7.5,
        to_be_minutes=1.5,
        sla_minutes=2.0,
    ),
    DocumentTemplate(
        code="TPL-MIG-02",
        doc_type="Миграционная карта",
        required_fields="Серия, Номер, Дата въезда, Срок пребывания до, Цель визита",
        validation_rule="Серия: ^\\d{4}$; Номер: ^\\d{7}$; Дата: ДД.ММ.ГГГГ",
        analysis_mode="OCR + Llama 3.2",
        as_is_minutes=5.0,
        to_be_minutes=1.0,
        sla_minutes=1.5,
    ),
    DocumentTemplate(
        code="TPL-PAT-03",
        doc_type="Патент / Разрешение на работу",
        required_fields="Серия/Номер патента, ИНН, Регион действия, Дата выдачи, Должность",
        validation_rule="ИНН: ^\\d{12}$; Регион: Красноярский край",
        analysis_mode="Vision (LLaVA 7B)",
        as_is_minutes=9.0,
        to_be_minutes=2.2,
        sla_minutes=3.0,
    ),
    DocumentTemplate(
        code="TPL-REG-04",
        doc_type="Уведомление о прибытии / Регистрация",
        required_fields="Адрес пребывания в г. Норильск, Принимающая сторона, ИНН/ОГРН организации, Срок регистрации, Подпись и печать",
        validation_rule="ИНН юр. лица: ^\\d{10}$; наличие печати и подписи",
        analysis_mode="OCR + LLaVA 7B (проверка печати)",
        as_is_minutes=8.0,
        to_be_minutes=1.8,
        sla_minutes=2.5,
    ),
    DocumentTemplate(
        code="TPL-LST-05",
        doc_type="Списки командированных (табличный PDF/DOCX)",
        required_fields="№ п/п, ФИО, Гражданство, Номер документа, Подразделение ЗФ, Даты командировки",
        validation_rule="Табличная целостность, непустые поля ФИО и номера документа",
        analysis_mode="Прямое чтение таблиц + Llama 3.2 JSON-mode",
        as_is_minutes=22.0,
        to_be_minutes=3.5,
        sla_minutes=5.0,
    ),
]


SEED_DOCUMENTS = [
    RecognizedDocument(
        doc_id="DOC-2026-001",
        template_code="TPL-PAS-01",
        person_name="Каримов Азизбек Рустамович",
        department="Рудник «Октябрьский»",
        status="Verified",
        analysis_mode_used="OCR + Llama 3.2",
        ocr_confidence=0.96,
        error_code=None,
        processing_seconds=14,
        folder_location="/archive_processed",
        notes="Проверено оператором АУ, готово к выгрузке в АС «Учёт визитов».",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-002",
        template_code="TPL-PAS-01",
        person_name="Рахимов Дилшод Сафарович",
        department="Надеждинский металлургический завод",
        status="NeedsReview",
        analysis_mode_used="OCR + Llama 3.2",
        ocr_confidence=0.64,
        error_code="DM-204",
        processing_seconds=19,
        folder_location="/incidents_failed",
        notes="Блики на ламинации паспорта, зона MRZ подсвечена красным.",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-003",
        template_code="TPL-PAT-03",
        person_name="Ахмедов Бахтиёр Нуруллоевич",
        department="Талнахская обогатительная фабрика",
        status="NeedsReview",
        analysis_mode_used="Vision (LLaVA 7B)",
        ocr_confidence=0.81,
        error_code="DM-209",
        processing_seconds=28,
        folder_location="/inbox_scans",
        notes="Извлечённый ИНН содержит 11 цифр вместо 12 (ошибка валидации по шаблону).",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-004",
        template_code="TPL-REG-04",
        person_name="Турсунов Шерзод Алишерович",
        department="Медный завод",
        status="Failed",
        analysis_mode_used="OCR + LLaVA 7B",
        ocr_confidence=0.0,
        error_code="DM-105",
        processing_seconds=6,
        folder_location="/incidents_failed",
        notes="Скан загружен с поворотом ~90 градусов, превышен предел автовыравнивания.",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-005",
        template_code="TPL-MIG-02",
        person_name="Исмоилов Фаррух Бобоевич",
        department="Заполярная строительная компания",
        status="Exported",
        analysis_mode_used="OCR + Llama 3.2",
        ocr_confidence=0.94,
        error_code=None,
        processing_seconds=11,
        folder_location="/archive_processed",
        notes="Подтверждено верификатором и отправлено HTTPS POST на шину 1С.",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-006",
        template_code="TPL-LST-05",
        person_name="Список подрядной бригады №14 (18 чел.)",
        department="ГИВЦ / Административное управление",
        status="Failed",
        analysis_mode_used="OCR + Llama 3.2",
        ocr_confidence=0.89,
        error_code="DM-401",
        processing_seconds=25,
        folder_location="/inbox_scans",
        notes="Попытка автоматического экспорта до нажатия кнопки «Подтвердить».",
    ),
    RecognizedDocument(
        doc_id="DOC-2026-007",
        template_code="TPL-PAT-03",
        person_name="Юлдашев Жахонгир Мансурович",
        department="Норильскникельремонт",
        status="Failed",
        analysis_mode_used="Vision (LLaVA 7B)",
        ocr_confidence=0.0,
        error_code="DM-302",
        processing_seconds=120,
        folder_location="/incidents_failed",
        notes="Таймаут локального инференса Ollama при пиковой пакетной очереди.",
    ),
]


def init_db() -> None:
    """Создаёт таблицы в БД и заполняет начальными данными, если таблицы пусты."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        has_templates = db.scalar(select(DocumentTemplate.code).limit(1))
        if not has_templates:
            db.add_all(SEED_TEMPLATES)
            db.commit()

        has_docs = db.scalar(select(RecognizedDocument.doc_id).limit(1))
        if not has_docs:
            db.add_all(SEED_DOCUMENTS)
            db.commit()
