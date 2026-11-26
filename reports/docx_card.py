"""Карточка объявления в формате DOCX."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from . import money

STATUS = {
    "pending": "На модерации",
    "published": "Опубликовано",
    "hidden": "Скрыто",
    "rejected": "Отклонено",
}


def _date(value: Any) -> str:
    return value.strftime("%d.%m.%Y %H:%M") if value else "—"


def render_listing_card(item: dict[str, Any]) -> bytes:
    """Возвращает готовый файл .docx в виде набора байтов."""
    document = Document()
    section = document.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2)

    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)

    heading = document.add_heading("Карточка объявления", level=1)
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption = document.add_paragraph(f"№ {item['listing_id']} от {_date(item.get('created_at'))}")
    caption.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    fields = [
        ("Название", item["title"]),
        ("Категория", item["category_name"]),
        ("Продавец", item["seller_name"]),
        ("Телефон продавца", item.get("seller_phone") or "—"),
        ("E-mail продавца", item.get("seller_email") or "—"),
        ("Цена", money(item["price"])),
        ("Статус", STATUS.get(str(item["status"]), str(item["status"]))),
        ("Просмотров", str(item.get("views_count", 0))),
        ("Дата публикации", _date(item.get("published_at"))),
        ("Продвижение", item.get("promotion_name") or "не используется"),
        ("Описание", item["description"]),
    ]
    table = document.add_table(rows=len(fields), cols=2)
    table.style = "Table Grid"
    for index, (name, value) in enumerate(fields):
        table.cell(index, 0).text = name
        table.cell(index, 1).text = str(value)
        for paragraph in table.cell(index, 0).paragraphs:
            for run in paragraph.runs:
                run.bold = True

    document.add_paragraph()
    footer = document.add_paragraph("Сформировано приложением «Доска объявлений»")
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()
