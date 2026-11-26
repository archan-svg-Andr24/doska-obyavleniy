"""Проверка генераторов DOCX, XLSX и PDF."""
from datetime import datetime
from decimal import Decimal
from io import BytesIO

from docx import Document
from openpyxl import load_workbook

from reports.docx_card import render_listing_card
from reports.pdf_receipt import render_receipt
from reports.xlsx_price import render_price_list

LISTING = {
    "listing_id": 101,
    "title": "Смартфон Samsung Galaxy S23",
    "description": "Полностью исправный смартфон, комплект и коробка сохранены.",
    "price": Decimal("45000.00"),
    "status": "published",
    "category_name": "Электроника",
    "seller_name": "Смирнов А.В.",
    "seller_phone": "+79161234567",
    "seller_email": "smirnov@example.com",
    "views_count": 12,
    "created_at": datetime(2026, 11, 24, 10, 15),
    "published_at": datetime(2026, 11, 24, 11, 0),
    "promotion_name": "Премиум-размещение",
}
RECEIPT = {
    "receipt_number": "КВ-20261124-0001",
    "listing_id": 101,
    "title": "Смартфон Samsung Galaxy S23",
    "seller_name": "Смирнов А.В.",
    "seller_phone": "+79161234567",
    "purpose": "Продвижение «Премиум-размещение», 30 дн.",
    "paid_at": datetime(2026, 11, 24),
    "amount": Decimal("499.00"),
    "payment_status": "paid",
}


def test_docx_card():
    content = render_listing_card(LISTING)
    assert content.startswith(b"PK")
    document = Document(BytesIO(content))
    text = "\n".join(p.text for p in document.paragraphs)
    tables_text = " ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    assert "Карточка объявления" in text
    assert "Смартфон Samsung Galaxy S23" in tables_text
    assert "45 000.00 ₽" in tables_text


def test_xlsx_price_list():
    content = render_price_list("Электроника", [
        {"listing_id": 101, "title": "Смартфон", "description": "Описание товара",
         "price": Decimal("45000"), "seller_name": "Смирнов А.В.", "status": "published"}
    ])
    assert content.startswith(b"PK")
    workbook = load_workbook(BytesIO(content))
    sheet = workbook.active
    assert "Прайс-лист категории" in sheet["A1"].value
    assert sheet["A3"].value == 101
    assert sheet["D3"].value == 45000
    assert sheet["F3"].value == "Опубликовано"


def test_pdf_receipt():
    content = render_receipt(RECEIPT)
    assert content.startswith(b"%PDF")
    assert len(content) > 1000
