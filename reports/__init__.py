"""Генераторы печатных форм: DOCX, XLSX и PDF."""

from decimal import Decimal


def money(value: object) -> str:
    """Форматирует денежную сумму: 45000 -> '45 000.00 ₽'."""
    amount = Decimal(str(value or 0))
    return f"{amount:,.2f} ₽".replace(",", " ").replace(" ", " ")
