"""Прайс-лист объявлений категории в формате XLSX."""
from __future__ import annotations

from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

STATUS = {
    "pending": "На модерации",
    "published": "Опубликовано",
    "hidden": "Скрыто",
    "rejected": "Отклонено",
}
HEADERS = ["ID", "Название", "Описание", "Цена, ₽", "Продавец", "Статус"]
WIDTHS = [8, 42, 60, 16, 28, 20]


def render_price_list(category_name: str, rows: list[dict[str, Any]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Прайс-лист"

    sheet.merge_cells("A1:F1")
    title = sheet["A1"]
    title.value = f"Прайс-лист категории «{category_name}»"
    title.font = Font(name="Times New Roman", size=16, bold=True)
    title.alignment = Alignment(horizontal="center", vertical="center")
    sheet.row_dimensions[1].height = 28

    thin = Side(style="thin", color="B7C3D0")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for column, header in enumerate(HEADERS, start=1):
        cell = sheet.cell(row=2, column=column, value=header)
        cell.font = Font(name="Times New Roman", size=12, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2563EB")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = border
        sheet.column_dimensions[get_column_letter(column)].width = WIDTHS[column - 1]
    sheet.row_dimensions[2].height = 22

    for offset, item in enumerate(rows, start=3):
        values = [
            item["listing_id"],
            item["title"],
            item["description"],
            float(item["price"]),
            item["seller_name"],
            STATUS.get(str(item["status"]), str(item["status"])),
        ]
        for column, value in enumerate(values, start=1):
            cell = sheet.cell(row=offset, column=column, value=value)
            cell.font = Font(name="Times New Roman", size=11)
            cell.alignment = Alignment(vertical="top", wrap_text=column in (2, 3))
            cell.border = border
            if column == 4:
                cell.number_format = '#,##0.00" ₽"'

    sheet.freeze_panes = "A3"
    sheet.auto_filter.ref = f"A2:F{max(2, len(rows) + 2)}"

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
