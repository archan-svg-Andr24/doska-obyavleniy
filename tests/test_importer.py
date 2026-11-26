"""Проверка разбора и валидации XLSX."""
from io import BytesIO

from openpyxl import Workbook

from importer.xlsx_reader import ImportFormatError, parse_and_validate, read_rows

HEADERS = ["Название", "Описание", "Цена", "Категория", "Продавец"]


def make_xlsx(rows: list[list]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(HEADERS)
    for row in rows:
        sheet.append(row)
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def test_read_rows():
    header, rows = read_rows(make_xlsx([
        ["Товар", "Достаточно длинное описание", 100, "Электроника", "Смирнов А.В."],
    ]))
    assert "название" in header
    assert len(rows) == 1
    assert rows[0]["row"] == 2


def test_validate_valid_and_invalid_rows():
    data = make_xlsx([
        ["Смартфон", "Полностью исправный телефон", "45 000,50", "Электроника", "Смирнов А.В."],
        ["Х", "коротко", "abc", "Нет такой категории", "Нет такого продавца"],
    ])
    valid, errors, view, total = parse_and_validate(
        data, {"Электроника"}, {"Смирнов А.В."}
    )
    assert total == 2
    assert len(valid) == 1
    assert str(valid[0]["price"]) == "45000.50"
    assert len(errors) >= 5
    assert view[0]["valid"] is True
    assert view[1]["valid"] is False


def test_missing_columns():
    workbook = Workbook()
    workbook.active.append(["Название", "Цена"])
    buffer = BytesIO()
    workbook.save(buffer)
    try:
        read_rows(buffer.getvalue())
    except ImportFormatError as exc:
        assert "Отсутствуют обязательные колонки" in str(exc)
    else:
        raise AssertionError("Ожидалась ошибка формата")
