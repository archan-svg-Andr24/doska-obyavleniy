"""Общие помощники экранов: диалоги, выпадающие списки, выделенная строка."""
from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QMessageBox,
    QTableWidget,
    QWidget,
)

from .ui import DataTable


def selected_row(table: QTableWidget) -> dict | None:
    """Возвращает запись, сохранённую в выделенной строке."""
    items = table.selectedItems()
    if not items:
        return None
    row = table.currentRow()
    if row < 0:
        return None
    data = table.item(row, 0).data(Qt.ItemDataRole.UserRole) if table.item(row, 0) else None
    return dict(data) if data else None


def fill_combo(
    combo: QComboBox,
    items: Sequence[dict],
    label_key: str,
    id_key: str,
    *,
    all_label: str | None = None,
    prefix: str | None = None,
) -> None:
    """Заполняет список парами «подпись — идентификатор»."""
    combo.blockSignals(True)
    combo.clear()
    if all_label is not None:
        combo.addItem(all_label, None)
    for item in items:
        text = str(item.get(label_key, ""))
        if prefix and item.get(prefix):
            text = f"{item[prefix]} — {text}"
        combo.addItem(text, item.get(id_key))
    combo.blockSignals(False)


def show_error(parent, message: str, *, title: str = "Ошибка") -> None:
    box = QMessageBox(QMessageBox.Icon.Warning, title, message, parent=parent)
    box.setButtonText(box.button(QMessageBox.StandardButton.Ok), "Понятно")
    box.exec()


def show_info(parent, message: str, *, title: str = "Готово") -> None:
    box = QMessageBox(QMessageBox.Icon.Information, title, message, parent=parent)
    box.setButtonText(box.button(QMessageBox.StandardButton.Ok), "Хорошо")
    box.exec()


def confirm(parent, message: str, *, title: str = "Подтверждение") -> bool:
    box = QMessageBox(QMessageBox.Icon.Question, title, message, parent=parent)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    box.setButtonText(box.button(QMessageBox.StandardButton.Yes), "Да")
    box.setButtonText(box.button(QMessageBox.StandardButton.No), "Отмена")
    box.setDefaultButton(QMessageBox.StandardButton.No)
    return box.exec() == QMessageBox.StandardButton.Yes


def clear_table(table: DataTable) -> None:
    table.setRowCount(0)


def badge_widget(bg: str, fg: str, text: str, parent: QWidget | None = None) -> QWidget:
    from .ui import Pill

    return Pill(text, bg, fg, parent=parent)


def money_cell(value: Any) -> str:
    from ..theme import money

    return money(value)
