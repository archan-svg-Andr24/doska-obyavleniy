"""Чтение и валидация строк XLSX перед загрузкой в базу данных.

Ожидаемые столбцы (допустимы русские и английские названия):
    Название / title, Описание / description, Цена / price,
    Категория / category, Продавец / seller.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import load_workbook

COLUMNS: dict[str, tuple[str, ...]] = {
    "title": ("название", "наименование", "title"),
    "description": ("описание", "description"),
    "price": ("цена", "price"),
    "category": ("категория", "category"),
    "seller": ("продавец", "seller"),
}
REQUIRED = tuple(COLUMNS)


class ImportFormatError(Exception):
    """Файл не является корректным XLSX или не содержит нужных колонок."""


def _as_text(value: object) -> str:
    return "" if value is None else str(value).strip()


def read_rows(file_bytes: bytes) -> tuple[list[str], list[dict]]:
    """Возвращает заголовок и список словарей «номер строки -> значения»."""
    try:
        workbook = load_workbook(BytesIO(file_bytes), data_only=True, read_only=True)
    except Exception as exc:  # openpyxl выдаёт разные типы ошибок
        raise ImportFormatError("Не удалось прочитать XLSX-файл") from exc
    sheet = workbook.active
    iterator = sheet.iter_rows(values_only=True)
    try:
        header = [_as_text(v).lower() for v in next(iterator)]
    except StopIteration as exc:
        raise ImportFormatError("Файл не содержит данных") from exc

    mapping: dict[int, str] = {}
    for index, title in enumerate(header):
        for field, aliases in COLUMNS.items():
            if title in aliases:
                mapping[index] = field
    missing = [field for field in REQUIRED if field not in mapping.values()]
    if missing:
        raise ImportFormatError("Отсутствуют обязательные колонки: " + ", ".join(missing))

    rows: list[dict] = []
    for number, values in enumerate(iterator, start=2):
        if all(v is None or _as_text(v) == "" for v in values):
            continue
        row = {"row": number}
        for index, field in mapping.items():
            row[field] = values[index] if index < len(values) else None
        rows.append(row)
    workbook.close()
    return header, rows


def validate_rows(
    rows: list[dict],
    categories: set[str],
    sellers: set[str],
    *,
    preview: bool = False,
) -> tuple[list[dict], list[dict], list[dict]]:
    """Возвращает (корректные строки, ошибки, предпросмотр)."""
    valid: list[dict] = []
    errors: list[dict] = []
    view: list[dict] = []

    for raw in rows:
        number = int(raw["row"])
        title = _as_text(raw.get("title"))
        description = _as_text(raw.get("description"))
        category = _as_text(raw.get("category"))
        seller = _as_text(raw.get("seller"))
        price_text = _as_text(raw.get("price")).replace(" ", "").replace("\u00a0", "").replace("₽", "")
        price_text = price_text.replace(",", ".")

        row_errors: list[dict] = []

        def fail(field: str, message: str) -> None:
            row_errors.append({"row": number, "field": field, "message": message})

        if not 3 <= len(title) <= 200:
            fail("title", "Название должно содержать от 3 до 200 символов")
        if len(description) < 10:
            fail("description", "Описание должно содержать не менее 10 символов")
        try:
            price = Decimal(price_text)
            if price <= 0:
                fail("price", "Цена должна быть положительной")
        except (InvalidOperation, ValueError):
            price = None
            fail("price", "Цена должна быть числом")
        if not category:
            fail("category", "Категория не указана")
        elif category not in categories:
            fail("category", f"Категория «{category}» отсутствует в справочнике")
        if not seller:
            fail("seller", "Продавец не указан")
        elif seller not in sellers:
            fail("seller", f"Продавец «{seller}» отсутствует в справочнике")

        view.append(
            {
                "row": number,
                "title": title,
                "description": description[:60],
                "price": price_text,
                "category": category,
                "seller": seller,
                "valid": not row_errors,
                "errors": [e["message"] for e in row_errors],
            }
        )
        errors.extend(row_errors)
        if not row_errors and price is not None:
            valid.append(
                {
                    "row": number,
                    "title": title,
                    "description": description,
                    "price": price,
                    "category": category,
                    "seller": seller,
                }
            )
    return valid, errors, view


def parse_and_validate(
    file_bytes: bytes,
    categories: set[str],
    sellers: set[str],
    *,
    preview_rows: int | None = None,
) -> tuple[list[dict], list[dict], list[dict], int]:
    """Удобная обёртка для серверных обработчиков."""
    _, raw_rows = read_rows(file_bytes)
    total = len(raw_rows)
    if preview_rows is not None:
        raw_rows = raw_rows[:preview_rows]
    valid, errors, view = validate_rows(raw_rows, categories, sellers, preview=preview_rows is not None)
    return valid, errors, view, total
