"""Раздел «Импорт данных» по макету `import_form.svg`.

Четыре шага: выбор файла → предпросмотр и валидация → загрузка в БД → журнал.
Строки с ошибками подсвечиваются красным, прогресс и сводка — как в макете.
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import PALETTE, money, plural
from .common import show_error, show_info
from .ui import DataTable, button, card, cell, divider, field, table_with_empty_state, transparent

HEADERS = ["№", "Название", "Описание", "Цена", "Категория", "Продавец", "Проверка"]


class ImportView(QWidget):
    def __init__(self, api: ApiClient, status_callback, parent=None):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        self.file_path: Path | None = None
        self.errors: list[dict] = []
        self._total = 0
        self._valid = 0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        layout.addWidget(self._build_chooser())
        layout.addWidget(self._build_preview(), 3)
        layout.addWidget(self._build_actions())
        layout.addWidget(self._build_log(), 2)

    # -------------------------------------------------------------- выбор файла
    def _build_chooser(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(13, 10, 13, 10)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.choose_button = button("Выбрать файл .xlsx", "primary", width=175, height=34, icon="📂")
        self.path_field = QLineEdit()
        self.path_field.setReadOnly(True)
        self.path_field.setFixedHeight(34)
        self.path_field.setPlaceholderText("Файл не выбран")
        self.path_field.setStyleSheet(
            f"QLineEdit {{ background: {PALETTE['surface_soft']}; color: {PALETTE['text']};"
            " border: 1px solid #CBD5E1; border-radius: 4px; padding: 5px 10px; }"
        )
        row.addWidget(self.choose_button)
        row.addWidget(self.path_field, 1)
        box.addLayout(row)
        self.choose_button.clicked.connect(self.choose_file)
        return frame

    # -------------------------------------------------------------- предпросмотр
    def _build_preview(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        head = QWidget()
        transparent(head)
        head_layout = QHBoxLayout(head)
        head_layout.setContentsMargins(16, 12, 16, 8)
        title = QLabel("Предпросмотр данных и валидация (первые строки файла)")
        title.setObjectName("card-title")
        head_layout.addWidget(title)
        head_layout.addStretch(1)
        self.preview_note = QLabel("")
        self.preview_note.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11.5px;")
        head_layout.addWidget(self.preview_note)
        box.addWidget(head)
        self.preview = DataTable(HEADERS, row_height=40)
        # Название и описание делят свободное место: при 1024 px заголовок
        # «Название» больше не сводится к «На».
        self.preview.set_columns([40, None, None, 88, 100, 110, 108])
        box.addWidget(self.preview, 1)
        table_with_empty_state(
            self.preview,
            "Данные не загружены",
            "Выберите файл .xlsx и нажмите «Проверить»",
        )
        return frame

    # ------------------------------------------------------------- действия
    def _build_actions(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(13, 10, 13, 12)
        box.setSpacing(8)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.upload_button = button("Загрузить в БД", "success", width=165, height=34, icon="⬆")
        self.export_button = button("Экспорт ошибок (.txt)", "amber", width=180, height=34, icon="📄")
        row.addWidget(self.upload_button)
        row.addWidget(self.export_button)
        row.addSpacing(16)

        progress_box = QVBoxLayout()
        progress_box.setSpacing(4)
        self.progress_label = QLabel("Прогресс загрузки: 0%")
        self.progress_label.setStyleSheet(f"color: {PALETTE['text_soft']}; font-size: 11px;")
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(12)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        progress_box.addWidget(self.progress_label)
        progress_box.addWidget(self.progress)
        row.addLayout(progress_box, 1)
        box.addLayout(row)

        self.upload_button.clicked.connect(self.upload)
        self.export_button.clicked.connect(self.export_errors)
        self.upload_button.setEnabled(False)
        self.export_button.setEnabled(False)
        return frame

    # ------------------------------------------------------------------ журнал
    def _build_log(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(13, 10, 13, 12)
        box.setSpacing(8)
        head = QHBoxLayout()
        title = QLabel("Лог импорта и сводка результатов:")
        title.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 13px; font-weight: bold;")
        clear = button("Очистить", "secondary", width=92, height=24)
        clear.clicked.connect(lambda: self.log.clear())
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(clear)
        box.addLayout(head)
        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(96)
        self.log.setMaximumBlockCount(500)
        box.addWidget(self.log, 1)
        return frame

    # ------------------------------------------------------------------- шаги
    def choose_file(self) -> None:
        from PySide6.QtWidgets import QFileDialog

        filename, _ = QFileDialog.getOpenFileName(self, "Выбрать файл Excel", "", "Excel (*.xlsx)")
        if not filename:
            return
        self.file_path = Path(filename)
        self.path_field.setText(str(self.file_path))
        self._write(f"Выбран файл: {self.file_path}", "info")
        self.check()

    def _bytes(self) -> bytes | None:
        if not self.file_path or not self.file_path.exists():
            show_error(self, "Сначала выберите файл .xlsx")
            return None
        return self.file_path.read_bytes()

    def check(self) -> None:
        data = self._bytes()
        if data is None:
            return
        try:
            result = self.api.upload("/api/import/preview", data, self.file_path.name)
        except ApiError as exc:
            show_error(self, str(exc))
            return
        self.errors = list(result.get("errors") or [])
        self._total = int(result.get("total_rows") or 0)
        self._valid = int(result.get("valid_rows") or 0)
        self._fill_preview(result.get("rows") or [])

        shown = len(result.get("rows") or [])
        self.preview_note.setText(
            f"Всего строк: {self._total} · корректных: {self._valid} · ошибок: {len(self.errors)}"
        )
        self._write(f"Файл прочитан. Всего строк: {self._total}.", "info")
        for error in self.errors:
            self._write(f"Ошибка в строке {error['row']}: {error['message']}", "error")
        self._write(
            f"Проверка завершена: корректных из показанных {shown} — "
            f"{sum(1 for row in result.get('rows') or [] if row.get('valid'))}, "
            f"ошибок {len(self.errors)}.",
            "ok",
        )
        self.upload_button.setEnabled(self._valid > 0)
        self.export_button.setEnabled(bool(self.errors))
        self._set_progress(0, f"К загрузке готово {self._valid} из {self._total}")
        self.say(f"Сводка: всего {self._total} | корректных {self._valid} | ошибок {len(self.errors)}")

    def upload(self) -> None:
        data = self._bytes()
        if data is None:
            return
        try:
            result = self.api.upload("/api/import/commit", data, self.file_path.name)
        except ApiError as exc:
            show_error(self, str(exc))
            return
        self.errors = list(result.get("errors") or [])
        inserted = int(result.get("inserted") or 0)
        skipped = int(result.get("skipped") or 0)
        total = int(result.get("total_rows") or self._total)
        for error in self.errors:
            self._write(f"Пропущена строка {error['row']}: {error['message']}", "error")
        self._write(
            f"Импорт завершён. Загружено {inserted} {plural(inserted, 'запись', 'записи', 'записей')}, "
            f"пропущено {skipped}.",
            "ok",
        )
        self._set_progress(
            100,
            f"Прогресс загрузки: 100% ({inserted} из {total} строк загружено)",
        )
        self.export_button.setEnabled(bool(self.errors))
        self.say(f"Сводка: всего {total} | успешно {inserted} | ошибок {skipped}")
        show_info(self, f"Загружено {inserted} записей")

    def export_errors(self) -> None:
        if not self.errors:
            return
        from PySide6.QtWidgets import QFileDialog

        filename, _ = QFileDialog.getSaveFileName(
            self, "Экспорт ошибок", "import_errors.txt", "Текст (*.txt)")
        if not filename:
            return
        lines = [f"Строка {e['row']}, поле {e['field']}: {e['message']}" for e in self.errors]
        target = Path(filename)
        if target.suffix.lower() != ".txt":
            target = target.with_suffix(".txt")
        target.write_text("\n".join(lines), encoding="utf-8")
        self._write(f"Ошибки выгружены в файл: {target}", "info")
        show_info(self, f"Ошибки сохранены: {target}")

    # --------------------------------------------------------------- отрисовка
    def _fill_preview(self, rows: list[dict]) -> None:
        table = self.preview
        table.setRowCount(0)
        table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            table.setRowHeight(index, 40)
            valid = bool(row.get("valid"))
            tint = None if valid else "#FEF2F2"
            cell(table, index, 0, text=str(row.get("row")), payload=row, muted=True, tint=tint)
            cell(table, index, 1, text=str(row.get("title") or ""), payload=row, bold=True, tint=tint)
            cell(table, index, 2, text=str(row.get("description") or ""), payload=row, muted=True, tint=tint)
            cell(table, index, 3, text=money(row.get("price")), payload=row, bold=not valid, tint=tint,
                 align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            cell(table, index, 4, text=str(row.get("category") or ""), payload=row, muted=True, tint=tint)
            cell(table, index, 5, text=str(row.get("seller") or ""), payload=row, muted=True, tint=tint)
            errors = row.get("errors")
            message = "; ".join(
                str(item.get("message", item)) if isinstance(item, dict) else str(item)
                for item in errors
            ) if errors else ""
            label = "✔ Валидно" if valid else "✖ " + (message or "Ошибка")
            colors = ("#DCFCE7", "#166534") if valid else ("#FEE2E2", "#991B1B")
            cell(table, index, 6, text=label, payload=row, pill=label, colors=colors, tint=tint)

    def _set_progress(self, value: int, text: str) -> None:
        self.progress.setValue(value)
        self.progress_label.setText(text)

    def _write(self, message: str, kind: str = "info") -> None:
        from datetime import datetime

        stamp = datetime.now().strftime("%H:%M:%S")
        color = {"error": "#F87171", "ok": "#4ADE80", "info": "#94A3B8"}.get(kind, "#94A3B8")
        cursor = self.log.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        cursor.insertText(f"[{stamp}] {message}\n", fmt)
        self.log.setTextCursor(cursor)
        self.log.ensureCursorVisible()
