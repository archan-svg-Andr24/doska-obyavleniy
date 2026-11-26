"""Раздел «Отчеты» по макету `reports_form.svg`.

Три блока-колонки с цветной полосой сверху: .docx, .xlsx, .pdf.
Внизу — индикатор генерации и уведомление о сохранённом файле.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import PALETTE, fmt_date, money
from .common import fill_combo, show_error, show_info
from .ui import button, card, divider, hint, panel


class ReportsView(QWidget):
    def __init__(self, api: ApiClient, status_callback, parent=None):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        self._payments: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        columns = QHBoxLayout()
        columns.setSpacing(16)
        columns.addWidget(self._build_docx(), 1)
        columns.addWidget(self._build_xlsx(), 1)
        columns.addWidget(self._build_pdf(), 1)
        layout.addLayout(columns, 1)

        # Панель состояния генерации
        status_card, status_layout = card()
        status_layout.setContentsMargins(18, 12, 18, 12)
        status_layout.setSpacing(8)
        caption = QLabel("Статус генерации документа:")
        caption.setStyleSheet(f"color: {PALETTE['text']}; font-size: 12px; font-weight: bold;")
        status_layout.addWidget(caption)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        status_layout.addWidget(self.progress)
        self.notice = QLabel("Модуль генерации отчётов готов к работе")
        self.notice.setWordWrap(True)
        self.notice.setStyleSheet(
            f"background: {PALETTE['surface_soft']}; color: {PALETTE['text']};"
            " border: 1px solid #E2E8F0; border-radius: 4px; padding: 7px 12px; font-size: 12px;"
        )
        status_layout.addWidget(self.notice)
        layout.addWidget(status_card)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._progress_value = 0

    # ------------------------------------------------------------------ блоки
    def _build_docx(self) -> QWidget:
        frame, box = card(accent=PALETTE["primary"])
        box.setContentsMargins(18, 12, 18, 16)
        box.setSpacing(10)
        title = QLabel("1. Карточка объявления")
        title.setObjectName("card-title")
        box.addWidget(title)
        box.addWidget(self._tag("DOCX", "#DBEAFE", PALETTE["primary"]))
        box.addWidget(hint(
            "Генерирует документ Word с полной информацией: ID, название, категория, "
            "продавец, цена, описание.", green=False))
        self.listing = QComboBox()
        self.listing.setFixedHeight(34)
        box.addWidget(self._label("Выберите объявление (ID):"))
        box.addWidget(self.listing)
        box.addStretch(1)
        self.docx_button = button("Сформировать .docx", "primary", height=36)
        self.docx_button.clicked.connect(self.make_docx)
        box.addWidget(self.docx_button)
        return frame

    def _build_xlsx(self) -> QWidget:
        frame, box = card(accent=PALETTE["success"])
        box.setContentsMargins(18, 12, 18, 16)
        box.setSpacing(10)
        title = QLabel("2. Прайс-лист категории")
        title.setObjectName("card-title")
        box.addWidget(title)
        box.addWidget(self._tag("XLSX", "#DCFCE7", PALETTE["success"]))
        box.addWidget(hint(
            "Формирует таблицу Excel со списком всех объявлений выбранной категории "
            "(ID, название, цена и другие поля)."))
        box.addWidget(self._label("Выберите категорию:"))
        self.category = QComboBox()
        self.category.setFixedHeight(34)
        box.addWidget(self.category)
        box.addStretch(1)
        self.xlsx_button = button("Сформировать .xlsx", "success", height=36)
        self.xlsx_button.clicked.connect(self.make_xlsx)
        box.addWidget(self.xlsx_button)
        return frame

    def _build_pdf(self) -> QWidget:
        frame, box = card(accent=PALETTE["danger"])
        box.setContentsMargins(18, 12, 18, 16)
        box.setSpacing(10)
        title = QLabel("3. Квитанция об оплате")
        title.setObjectName("card-title")
        box.addWidget(title)
        box.addWidget(self._tag("PDF", "#FEE2E2", PALETTE["danger"]))
        box.addWidget(hint("Генерирует PDF-квитанцию об оплате размещения объявления."))
        box.addWidget(self._label("Платёж:"))
        self.payment = QComboBox()
        self.payment.setFixedHeight(34)
        self.payment.currentIndexChanged.connect(self._sync_amount)
        box.addWidget(self.payment)
        box.addWidget(self._label("Сумма оплаты (руб.):"))
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0.01, 1_000_000_000)
        self.amount.setDecimals(2)
        self.amount.setGroupSeparatorShown(True)
        self.amount.setFixedHeight(32)
        box.addWidget(self.amount)
        box.addStretch(1)
        self.pdf_button = button("Сформировать .pdf", "danger", height=36)
        self.pdf_button.clicked.connect(self.make_pdf)
        box.addWidget(self.pdf_button)
        return frame

    def _tag(self, text: str, bg: str, fg: str) -> QLabel:
        tag = QLabel(text)
        tag.setFixedSize(56, 20)
        tag.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tag.setStyleSheet(
            f"background: {bg}; color: {fg}; border-radius: 4px;"
            " font-size: 10px; font-weight: bold; letter-spacing: 0.5px;"
        )
        return tag

    def _label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("form-label")
        return label

    # ---------------------------------------------------------------- данные
    def refresh(self) -> None:
        try:
            listings = self.api.get("/api/listings")
            categories = self.api.get("/api/categories")
            payments = self.api.get("/api/payments")
        except ApiError as exc:
            show_error(self, str(exc))
            return
        self._payments = payments

        current = self.listing.currentData()
        self.listing.blockSignals(True)
        self.listing.clear()
        for row in listings:
            label = f"#{row['listing_id']} — {row['title']}"
            self.listing.addItem(label, row["listing_id"])
            self.listing.setItemData(
                self.listing.count() - 1, label, Qt.ItemDataRole.ToolTipRole)
        self.listing.blockSignals(False)
        if current is not None:
            position = self.listing.findData(current)
            if position >= 0:
                self.listing.setCurrentIndex(position)

        current = self.category.currentData()
        fill_combo(self.category, categories, "name", "category_id")
        if current is not None:
            position = self.category.findData(current)
            if position >= 0:
                self.category.setCurrentIndex(position)

        current = self.payment.currentData()
        self.payment.blockSignals(True)
        self.payment.clear()
        for row in payments:
            label = f"№{row['receipt_number']} — {row.get('listing_title', '')}"
            self.payment.addItem(label, row["payment_id"])
            self.payment.setItemData(
                self.payment.count() - 1, label, Qt.ItemDataRole.ToolTipRole)
        self.payment.blockSignals(False)
        if current is not None:
            position = self.payment.findData(current)
            if position >= 0:
                self.payment.setCurrentIndex(position)
        self.listing.setToolTip(self.listing.currentText())
        self.payment.setToolTip(self.payment.currentText())
        self._sync_amount()
        self.say(f"Отчеты: объявлений {len(listings)} · категорий {len(categories)} · платежей {len(payments)}")
    def _sync_amount(self) -> None:
        payment_id = self.payment.currentData()
        for row in self._payments:
            if row.get("payment_id") == payment_id:
                self.amount.setValue(float(row.get("amount") or 0))
                return

    # ------------------------------------------------------------- генерация
    def _start(self) -> None:
        self._progress_value = 0
        self.progress.setValue(0)
        self.notice.setText("Формирование документа…")
        self.notice.setStyleSheet(
            f"background: {PALETTE['surface_soft']}; color: {PALETTE['text']};"
            " border: 1px solid #E2E8F0; border-radius: 4px; padding: 7px 12px; font-size: 12px;"
        )
        self._timer.start(30)

    def _tick(self) -> None:
        self._progress_value = min(100, self._progress_value + 20)
        self.progress.setValue(self._progress_value)
        if self._progress_value >= 100:
            self._timer.stop()

    def _finish(self, message: str, *, success: bool = True, path: Path | None = None) -> None:
        self._timer.stop()
        self.progress.setValue(100)
        text = f"Файл успешно сохранён: {path}" if path else message
        self.notice.setText(text)
        if success:
            self.notice.setStyleSheet(
                "background: #DCFCE7; color: #166534; border: 1px solid #86EFAC;"
                " border-radius: 4px; padding: 7px 12px; font-size: 12px; font-weight: bold;"
            )
        else:
            self.notice.setStyleSheet(
                "background: #FEF2F2; color: #B91C1C; border: 1px solid #FCA5A5;"
                " border-radius: 4px; padding: 7px 12px; font-size: 12px; font-weight: bold;"
            )
        self.say(path.name if path else message)

    def _save(self, content: bytes, name: str, suffix: str, pattern: str) -> Path | None:
        from PySide6.QtWidgets import QFileDialog

        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить документ", name, pattern)
        if not filename:
            self._finish("Файл не сохранён: диалог закрыт без выбора пути", success=False)
            return None
        target = Path(filename)
        if target.suffix.lower() != suffix:
            target = target.with_suffix(suffix)
        target.write_bytes(content)
        return target

    def make_docx(self) -> None:
        if self.listing.currentData() is None:
            show_error(self, "Выберите объявление")
            return
        self._start()
        try:
            content, name = self.api.download(f"/api/reports/listing/{self.listing.currentData()}/docx")
        except ApiError as exc:
            self._finish(str(exc), success=False)
            show_error(self, str(exc))
            return
        target = self._save(content, name, ".docx", "Документ Word (*.docx)")
        if target:
            self._finish("", path=target)

    def make_xlsx(self) -> None:
        if self.category.currentData() is None:
            show_error(self, "Выберите категорию")
            return
        self._start()
        try:
            content, name = self.api.download(f"/api/reports/category/{self.category.currentData()}/xlsx")
        except ApiError as exc:
            self._finish(str(exc), success=False)
            show_error(self, str(exc))
            return
        target = self._save(content, name, ".xlsx", "Книга Excel (*.xlsx)")
        if target:
            self._finish("", path=target)

    def make_pdf(self) -> None:
        if self.payment.currentData() is None:
            show_error(self, "Выберите платёж")
            return
        self._start()
        try:
            content, name = self.api.download(f"/api/reports/receipt/{self.payment.currentData()}/pdf")
        except ApiError as exc:
            self._finish(str(exc), success=False)
            show_error(self, str(exc))
            return
        target = self._save(content, name, ".pdf", "PDF-документ (*.pdf)")
        if target:
            self._finish("", path=target)
