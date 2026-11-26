"""Раздел «Журнал модерации» по макету `moderation_log.svg`.

Панель фильтров, таблица с бейджами «было → стало» и сводка по журналу.
Журнал заполняется триггером БД, поэтому записи только для чтения.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import PALETTE, STATUS, fmt_date, fmt_time, plural
from .common import show_error
from .ui import DataTable, button, card, cell, field, hint, table_with_empty_state

HEADERS = ["Дата и время", "Объявление", "Модератор", "Изменение статуса", "Комментарий"]


class ModerationView(QWidget):
    def __init__(self, api: ApiClient, status_callback, parent=None):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        self._rows: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Фильтры
        filters_card, filters_layout = card()
        filters_layout.setContentsMargins(13, 8, 13, 10)
        self.status_filter = QComboBox()
        self.status_filter.setFixedSize(160, 30)
        self.status_filter.addItem("Все статусы", None)
        for key, (_bg, _fg, label) in STATUS.items():
            self.status_filter.addItem(label, key)
        self.listing_filter = QComboBox()
        self.listing_filter.setFixedSize(170, 30)
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("dd.MM.yyyy")
        self.date_from.setFixedSize(120, 30)
        self.date_from.setDate(self.date_from.date().currentDate().addDays(-30))
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("dd.MM.yyyy")
        self.date_to.setFixedSize(120, 30)
        self.date_to.setDate(self.date_to.date().currentDate())
        apply_button = button("Применить", "primary", width=92, height=30)
        reset_button = button("Сбросить", "secondary", width=86, height=30)

        row = QHBoxLayout()
        row.setSpacing(12)
        row.addLayout(self._labeled("Новый статус", self.status_filter))
        row.addLayout(self._labeled("Объявление", self.listing_filter))
        period = QVBoxLayout()
        period.setSpacing(4)
        period.setContentsMargins(0, 0, 0, 0)
        caption = QLabel("Период")
        caption.setObjectName("field-label")
        period.addWidget(caption)
        period.addLayout(self._date_range())
        row.addLayout(period)
        row.addStretch(1)
        row.addWidget(apply_button, 0, Qt.AlignmentFlag.AlignBottom)
        row.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignBottom)
        filters_layout.addLayout(row)
        layout.addWidget(filters_card)

        # Таблица
        table_card, table_layout = card()
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(0)
        self.table = DataTable(HEADERS, row_height=56)
        # Статусы («Скрыто → Опубликовано») получают ширину по содержимому,
        # объявление и комментарий делят оставшееся место поровну.
        self.table.set_columns([112, None, 96, 210, None])
        table_layout.addWidget(self.table, 1)
        table_with_empty_state(
            self.table,
            "Записей в журнале нет",
            "Запись появится автоматически при смене статуса объявления",
        )
        layout.addWidget(table_card, 1)

        note = hint(
            "Журнал заполняется автоматически: при смене статуса срабатывает триггер БД, "
            "запись нельзя изменить из интерфейса.",
            amber=True,
        )
        layout.addWidget(note)

        apply_button.clicked.connect(self.refresh)
        reset_button.clicked.connect(self.reset_filters)
        self.status_filter.currentIndexChanged.connect(lambda _i: self._apply_local_filters())

    @staticmethod
    def _labeled(text: str, widget: QWidget) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(4)
        box.setContentsMargins(0, 0, 0, 0)
        caption = QLabel(text)
        caption.setObjectName("field-label")
        box.addWidget(caption)
        box.addWidget(widget)
        return box

    def _date_range(self) -> QHBoxLayout:
        box = QHBoxLayout()
        box.setSpacing(6)
        box.addWidget(self.date_from)
        dash = QLabel("—")
        dash.setStyleSheet(f"color: {PALETTE['muted']};")
        box.addWidget(dash)
        box.addWidget(self.date_to)
        return box

    def refresh(self) -> None:
        try:
            rows = self.api.get("/api/moderation-log")
            listings = self.api.get("/api/listings")
        except ApiError as exc:
            show_error(self, str(exc))
            return
        self._titles = {
            row["listing_id"]: (row.get("title"), row.get("category_name")) for row in listings
        }
        self._rows = rows

        current = self.listing_filter.currentData()
        self.listing_filter.blockSignals(True)
        self.listing_filter.clear()
        self.listing_filter.addItem("Все объявления", None)
        for row in rows:
            listing_id = row.get("listing_id")
            title = self._titles.get(listing_id, ("", ""))[0] or f"#{listing_id}"
            label = f"#{listing_id} {title}"
            self.listing_filter.addItem(label, listing_id)
            self.listing_filter.setItemData(
                self.listing_filter.count() - 1, label, Qt.ItemDataRole.ToolTipRole)
        # убираем дубли объявлений, оставляя порядок появления
        seen: set = set()
        index = 1
        while index < self.listing_filter.count():
            data = self.listing_filter.itemData(index)
            if data in seen:
                self.listing_filter.removeItem(index)
                continue
            seen.add(data)
            index += 1
        if current is not None:
            position = self.listing_filter.findData(current)
            if position >= 0:
                self.listing_filter.setCurrentIndex(position)
        self.listing_filter.setToolTip(self.listing_filter.currentText())
        self.listing_filter.blockSignals(False)

        self._apply_local_filters()
        self.say(f"Записей в журнале: {len(rows)} {plural(len(rows), 'запись', 'записи', 'записей')}")

    def reset_filters(self) -> None:
        self.status_filter.setCurrentIndex(0)
        self.listing_filter.setCurrentIndex(0)
        self.date_from.setDate(self.date_from.date().currentDate().addDays(-30))
        self.date_to.setDate(self.date_to.date().currentDate())
        self._apply_local_filters()

    def _apply_local_filters(self) -> None:
        status = self.status_filter.currentData()
        listing_id = self.listing_filter.currentData()
        start = self.date_from.date().toPython()
        end = self.date_to.date().toPython()
        rows = []
        for row in self._rows:
            if status and row.get("new_status") != status:
                continue
            if listing_id is not None and row.get("listing_id") != listing_id:
                continue
            moment = fmt_date(row.get("changed_at"), with_time=False)
            try:
                current = __import__("datetime").datetime.strptime(moment, "%d.%m.%Y").date()
            except ValueError:
                current = None
            if current is not None and not (start <= current <= end):
                continue
            rows.append(row)
        self._fill(rows)

    def _fill(self, rows: list[dict]) -> None:
        table = self.table
        table.setRowCount(0)
        table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            table.setRowHeight(index, 56)
            title, category = self._titles.get(row.get("listing_id"), ("—", ""))
            cell(
                table, index, 0,
                text=fmt_date(row.get("changed_at"), with_time=False),
                payload=row, two_line=fmt_time(row.get("changed_at")), bold=True,
            )
            cell(
                table, index, 1,
                text=f"#{row.get('listing_id')} {title or ''}".strip(),
                payload=row, two_line=category or "",
            )
            moderator = row.get("moderator_login") or (
                "система" if row.get("moderator_id") is None else f"#{row.get('moderator_id')}"
            )
            cell(table, index, 2, text=str(moderator), payload=row)
            old = row.get("old_status")
            new = row.get("new_status")
            old_bg, old_fg, old_label = STATUS.get(str(old), (
                PALETTE["surface_soft"], PALETTE["text_soft"], "—"))
            new_bg, new_fg, new_label = STATUS.get(str(new), (
                PALETTE["surface_soft"], PALETTE["text_soft"], str(new)))
            cell(
                table, index, 3,
                text=f"{old_label} → {new_label}",
                payload=row, pill=f"{old_label} → {new_label}", colors=(new_bg, new_fg),
            )
            cell(table, index, 4, text=str(row.get("comment") or "—"), payload=row, muted=True)
