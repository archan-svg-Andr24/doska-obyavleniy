"""Палитра, статусы и форматирование значений — общие константы интерфейса.

Значения взяты из макетов папки `figma-проектирование интерфейсов`,
поэтому тема клиента и отчётные рисунки совпадают по цветам и подписям.
"""
from __future__ import annotations

from datetime import datetime

# --------------------------------------------------------------------- палитра
PALETTE = {
    "ink": "#0F172A",          # заголовки, основной текст
    "text": "#1E293B",         # текст таблиц
    "text_soft": "#475569",    # второстепенный текст
    "muted": "#64748B",        # подписи полей
    "faint": "#94A3B8",        # подсказки, плейсхолдеры
    "header": "#1E293B",       # шапка окна
    "header_soft": "#334155",  # кнопка «Выйти», кнопка закрытия
    "header_line": "#475569",
    "primary": "#2563EB",
    "primary_dark": "#1D4ED8",
    "primary_deep": "#1E40AF",
    "primary_soft": "#EFF6FF",
    "success": "#16A34A",
    "success_dark": "#15803D",
    "danger": "#DC2626",
    "danger_dark": "#B91C1C",
    "purple": "#7C3AED",
    "purple_dark": "#6D28D9",
    "purple_soft": "#F5F3FF",
    "purple_line": "#DDD6FE",
    "amber": "#F59E0B",
    "amber_soft": "#FEF3C7",
    "amber_ink": "#854D0E",
    "bg": "#F8FAFC",
    "surface": "#FFFFFF",
    "surface_soft": "#F1F5F9",
    "line": "#E2E8F0",
    "line_strong": "#CBD5E1",
    "teal": "#0F766E",
    "teal_soft": "#F0FDFA",
    "teal_line": "#99F6E4",
    "log_bg": "#0F172A",
}

# Статусы модерации: ключ -> (фон бейджа, цвет текста, подпись)
STATUS = {
    "published": ("#DCFCE7", "#166534", "Опубликовано"),
    "pending": ("#FEF9C3", "#854D0E", "На модерации"),
    "hidden": ("#E2E8F0", "#475569", "Скрыто"),
    "rejected": ("#FEE2E2", "#991B1B", "Отклонено"),
}

# Универсальные бейджи для справочников и платежей
BADGES = {
    "active": ("#DCFCE7", "#166534", "Активен"),
    "archived": ("#E2E8F0", "#475569", "Архив"),
    "paid": ("#DCFCE7", "#166534", "Оплачен"),
    "waiting": ("#FEF9C3", "#854D0E", "Ожидает"),
    "refunded": ("#FEE2E2", "#991B1B", "Возврат"),
    "True": ("#DCFCE7", "#166534", "Да"),
    "False": ("#E2E8F0", "#475569", "Нет"),
}

# Тарифы продвижения: ключ -> (название, описание, цена, срок, выделение)
TARIFFS = {
    "highlight": ("Выделение цветом", "Подсветка карточки в общем списке", "149 ₽", "7 дней"),
    "top": ("Поднятие в топ", "Закрепление в начале результатов поиска", "299 ₽", "7 дней"),
    "premium": ("Премиум-размещение", "Метка «Премиум», показ на главной и в топе выдачи", "499 ₽", "30 дней"),
}

# Стоимость тарифов в рублях — используется полем «Сумма к оплате».
TARIFF_PRICES = {"highlight": 149.0, "top": 299.0, "premium": 499.0}

ROLE_LABELS = {
    "admin": "Администратор",
    "moderator": "Модератор",
    "seller": "Продавец",
    "buyer": "Покупатель",
}

ORGANISATION_PREFIXES = ("ООО", "ИП", "АО", "ЗАО", "ПАО", "МУП", "ГУП")


# --------------------------------------------------------------- форматирование
def money(value) -> str:
    """Цена в формате макетов: `45 000.00 ₽`."""
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return "—"
    return f"{number:,.2f}".replace(",", " ") + " ₽"


def money_plain(value) -> str:
    """Сумма без знака валюты — для полей ввода и квитанций."""
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        return "0.00"
    return f"{number:,.2f}".replace(",", " ")


def parse_datetime(value) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip().replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def fmt_date(value, with_time: bool = True) -> str:
    moment = parse_datetime(value)
    if moment is None:
        return "—"
    return moment.strftime("%d.%m.%Y %H:%M" if with_time else "%d.%m.%Y")


def fmt_time(value) -> str:
    moment = parse_datetime(value)
    return moment.strftime("%H:%M") if moment else ""


def days_left(value) -> int | None:
    moment = parse_datetime(value)
    if moment is None:
        return None
    now = datetime.now(moment.tzinfo) if moment.tzinfo else datetime.now()
    return max(0, (moment - now).days)


def plural(number: int, one: str, few: str, many: str) -> str:
    number = abs(int(number))
    if number % 10 == 1 and number % 100 != 11:
        return one
    if 2 <= number % 10 <= 4 and not 12 <= number % 100 <= 14:
        return few
    return many


def short_name(full: str | None) -> str:
    """`Смирнов Алексей Викторович` → `Смирнов А.В.`; организации не меняются."""
    text = (full or "").strip()
    if not text:
        return "—"
    if "«" in text or text.upper().startswith(ORGANISATION_PREFIXES):
        return text
    parts = text.split()
    if len(parts) < 2:
        return text
    initials = "".join(f"{part[0]}." for part in parts[1:3] if part)
    return f"{parts[0]} {initials}"


def initials(full: str | None) -> str:
    parts = [part for part in (full or "").split() if part]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][0].upper()
    return (parts[0][0] + parts[1][0]).upper()


def status_pill(value: str | None) -> tuple[str, str, str]:
    return STATUS.get(str(value), (PALETTE["surface_soft"], PALETTE["text_soft"], str(value or "—")))


def badge(key: str, label: str | None = None) -> tuple[str, str, str]:
    bg, fg, text = BADGES.get(str(key), (PALETTE["surface_soft"], PALETTE["text_soft"], str(key)))
    return bg, fg, label or text
