"""Квитанция об оплате в формате PDF (reportlab, кириллический TTF)."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from . import money

_FONT = None
_FONT_CANDIDATES = (
    Path("C:/Windows/Fonts/arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
)


def _font_name() -> str:
    global _FONT
    if _FONT is None:
        for path in _FONT_CANDIDATES:
            if path.exists():
                pdfmetrics.registerFont(TTFont("ReportArial", str(path)))
                _FONT = "ReportArial"
                break
        else:
            _FONT = "Helvetica"  # кириллица будет недоступна, но файл сформируется
    return _FONT


def _date(value: Any) -> str:
    return value.strftime("%d.%m.%Y") if value else "—"


def render_receipt(item: dict[str, Any]) -> bytes:
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    font = _font_name()

    pdf.setFont(font, 18)
    pdf.drawCentredString(width / 2, height - 70, "КВИТАНЦИЯ № " + str(item["receipt_number"]))
    pdf.setFont(font, 11)
    pdf.drawCentredString(width / 2, height - 92, "об оплате размещения объявления")

    pdf.setFont(font, 12)
    y = height - 140
    lines = [
        ("Объявление", f"№{item['listing_id']} «{item.get('title') or item.get('listing_title', '')}»"),
        ("Продавец", str(item["seller_name"])),
        ("Телефон продавца", str(item.get("seller_phone") or "—")),
        ("Назначение платежа", str(item["purpose"])),
        ("Дата оплаты", _date(item.get("paid_at"))),
        ("Статус платежа", "Оплачен" if str(item.get("payment_status")) == "paid" else str(item.get("payment_status"))),
    ]
    for label, value in lines:
        pdf.drawString(60, y, label + ":")
        pdf.drawString(230, y, value[:75])
        y -= 28

    pdf.setLineWidth(1)
    pdf.line(60, y - 6, width - 60, y - 6)
    y -= 40
    pdf.setFont(font, 16)
    pdf.drawString(60, y, "Сумма к оплате: " + money(item["amount"]))

    pdf.setFont(font, 10)
    pdf.drawString(60, 70, " приложение «Доска объявлений», учебная практика УП.01")
    pdf.drawRightString(width - 60, 70, "Подпись: ____________")

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()
