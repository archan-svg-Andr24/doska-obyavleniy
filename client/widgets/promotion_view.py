"""Раздел «Продвижение» по макету `promotion_form.svg`.

Три блока: объявление → тариф → оплата и квитанция.
"""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import PALETTE, STATUS, TARIFFS, TARIFF_PRICES, days_left, fmt_date, money, plural
from .common import fill_combo, show_error, show_info
from .ui import DataTable, Pill, button, card, cell, field, hint, panel, table_with_empty_state, transparent

PAYMENT_COLUMNS = ["ID", "Квитанция", "Объявление", "Сумма", "Дата", "Назначение", "Статус"]
TARIFF_ORDER = ["highlight", "top", "premium"]


class TariffOption(QFrame):
    """Карточка тарифа с радиокнопкой — как в блоке «2. Тариф продвижения»."""

    chosen = Signal(str)

    def __init__(self, key: str, name: str, description: str, price: str, period: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(72)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        self._selected = False
        self._build(name, description, price, period)
        self._restyle()

    def _build(self, name: str, description: str, price: str, period: str) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 16, 10)
        layout.setSpacing(10)

        self.radio = QRadioButton()
        self.radio.setCursor(Qt.CursorShape.PointingHandCursor)
        self.radio.toggled.connect(lambda checked: checked and self.chosen.emit(self.key))
        layout.addWidget(self.radio, 0, Qt.AlignmentFlag.AlignVCenter)

        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.name_label = QLabel(name)
        self.name_label.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 12.5px; font-weight: bold;")
        self.desc_label = QLabel(description)
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11px;")
        texts.addWidget(self.name_label)
        texts.addWidget(self.desc_label)
        layout.addLayout(texts, 1)

        amounts = QVBoxLayout()
        amounts.setSpacing(2)
        self.price_label = QLabel(price)
        self.price_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.price_label.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 13px; font-weight: bold;")
        self.period_label = QLabel(period)
        self.period_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.period_label.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11px;")
        self.period_label.setMinimumWidth(56)
        amounts.addWidget(self.price_label)
        amounts.addWidget(self.period_label)
        layout.addLayout(amounts)

    def set_selected(self, value: bool) -> None:
        self._selected = value
        self.radio.blockSignals(True)
        self.radio.setChecked(value)
        self.radio.blockSignals(False)
        self._restyle()

    def _restyle(self) -> None:
        if self._selected:
            self.setStyleSheet(
                f"TariffOption {{ background: {PALETTE['purple_soft']};"
                f" border: 2px solid {PALETTE['purple']}; border-radius: 6px; }}"
            )
            self.name_label.setStyleSheet(f"color: {PALETTE['purple_dark']}; font-size: 12.5px; font-weight: bold;")
            self.desc_label.setStyleSheet(f"color: {PALETTE['purple']}; font-size: 11px;")
        else:
            self.setStyleSheet(
                f"TariffOption {{ background: {PALETTE['surface']};"
                f" border: 1px solid {PALETTE['line']}; border-radius: 6px; }}"
            )
            self.name_label.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 12.5px; font-weight: bold;")
            self.desc_label.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11px;")

    def mousePressEvent(self, event) -> None:  # noqa: N802
        self.chosen.emit(self.key)
        super().mousePressEvent(event)


class PromotionView(QWidget):
    def __init__(self, api: ApiClient, status_callback, parent=None):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        self._listings: list[dict] = []
        self._tariff = "premium"
        self._options: dict[str, TariffOption] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Содержимое в прокручиваемой области: блоки сохраняют пропорции макета
        # (372 px «объявление + тариф», 116 px оплата) и не сжимаются в узком окне.
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("promotion-content")
        content.setStyleSheet("QWidget#promotion-content { background: transparent; border: none; }")
        inner = QVBoxLayout(content)
        inner.setContentsMargins(0, 0, 4, 0)
        inner.setSpacing(12)
        scroll.setWidget(content)
        layout.addWidget(scroll)

        top = QHBoxLayout()
        top.setSpacing(16)
        listing_block = self._build_listing_block()
        tariff_block = self._build_tariff_block()
        listing_block.setMinimumWidth(330)
        tariff_block.setMinimumWidth(300)
        for block in (listing_block, tariff_block):
            block.setMinimumHeight(404)
            block.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        # Равные доли: при 1024 px тарифная колонка больше не обрезается
        # справа, а при широком окне блоки остаются сбалансированными.
        top.addWidget(listing_block, 1)
        top.addWidget(tariff_block, 1)
        inner.addLayout(top)
        inner.addWidget(self._build_payment_block())
        history = self._build_history_block()
        history.setFixedHeight(196)
        inner.addWidget(history)
        inner.addStretch(1)
        # Тариф по умолчанию выделяется после создания поля суммы.
        self._choose_tariff(self._selected_key)

    # --------------------------------------------------------------- блок 1
    def _build_listing_block(self) -> QWidget:
        frame, box = card(accent=PALETTE["primary"])
        box.setContentsMargins(18, 14, 18, 16)
        box.setSpacing(10)
        title = QLabel("1. Объявление")
        title.setObjectName("card-title")
        box.addWidget(title)

        self.listing = QComboBox()
        self.listing.setFixedHeight(34)
        self.listing.currentIndexChanged.connect(self._render_listing)
        box.addWidget(field("Выберите объявление", self.listing))

        preview, preview_layout = panel(PALETTE["bg"], "card-soft", padding=14)
        preview.setMinimumHeight(128)
        self.preview_title = QLabel("—")
        self.preview_title.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 13px; font-weight: bold;")
        self.preview_title.setWordWrap(True)
        self.preview_meta = QLabel("")
        self.preview_meta.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11.5px;")
        self.preview_price = QLabel("")
        self.preview_price.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 16px; font-weight: bold;")
        self.preview_status = Pill("", PALETTE["surface_soft"], PALETTE["text_soft"])
        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        status_row.addWidget(self.preview_status)
        status_row.addStretch(1)
        self.preview_views = QLabel("")
        self.preview_views.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11px;")
        status_row.addWidget(self.preview_views)
        self.preview_stamp = QLabel("")
        self.preview_stamp.setStyleSheet(f"color: {PALETTE['faint']}; font-size: 11px;")
        preview_layout.addWidget(self.preview_title)
        preview_layout.addWidget(self.preview_meta)
        preview_layout.addSpacing(4)
        price_row = QHBoxLayout()
        price_row.setContentsMargins(0, 0, 0, 0)
        price_row.addWidget(self.preview_price)
        price_row.addStretch(1)
        price_row.addWidget(self.preview_views)
        preview_layout.addLayout(price_row)
        preview_layout.addWidget(self.preview_status, 0, Qt.AlignmentFlag.AlignLeft)
        preview_layout.addWidget(self.preview_stamp)
        box.addWidget(preview)

        current, current_layout = panel(PALETTE["purple_soft"], "panel-purple", padding=12)
        current_title = QLabel("Текущее продвижение")
        current_title.setStyleSheet(f"color: {PALETTE['purple']}; font-size: 12px; font-weight: bold;")
        self.promotion_state = QLabel("Продвижение не оплачено")
        self.promotion_state.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 12px;")
        self.promotion_until = QLabel("Доступны все три тарифа")
        self.promotion_until.setWordWrap(True)
        self.promotion_until.setStyleSheet(f"color: {PALETTE['text_soft']}; font-size: 11.5px;")
        current_layout.addWidget(current_title)
        current_layout.addWidget(self.promotion_state)
        current_layout.addWidget(self.promotion_until)
        box.addWidget(current)
        box.addStretch(1)
        return frame

    # --------------------------------------------------------------- блок 2
    def _build_tariff_block(self) -> QWidget:
        frame, box = card(accent=PALETTE["purple"])
        box.setContentsMargins(18, 14, 18, 16)
        box.setSpacing(10)
        title = QLabel("2. Тариф продвижения")
        title.setObjectName("card-title")
        box.addWidget(title)
        self._group = QButtonGroup(self)
        for key in TARIFF_ORDER:
            name, description, price, period = TARIFFS[key]
            option = TariffOption(key, name, description, price, period, self)
            option.chosen.connect(self._choose_tariff)
            self._options[key] = option
            self._group.addButton(option.radio)
            box.addWidget(option)
        self._selected_key = "premium"

        notes, notes_layout = panel(PALETTE["bg"], "card-soft", padding=12)
        notes_layout.addWidget(hint(
            "Продвижение активируется сразу после оплаты и не меняет статус модерации."))
        notes_layout.addWidget(hint(
            "Одновременно действует только один тариф — новый заменяет текущий."))
        box.addWidget(notes)
        box.addStretch(1)
        return frame

    def _choose_tariff(self, key: str) -> None:
        self._tariff = key
        for option_key, option in self._options.items():
            option.set_selected(option_key == key)
        name, _description, _price, period = TARIFFS[key]
        if hasattr(self, "amount"):
            self.amount.setValue(TARIFF_PRICES.get(key, 0.0))
        self.say(f"Выбран тариф: {name} · {period}")

    # --------------------------------------------------------------- блок 3
    def _build_payment_block(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(18, 12, 18, 14)
        box.setSpacing(8)
        title = QLabel("3. Оплата и квитанция")
        title.setObjectName("card-title")
        box.addWidget(title)

        row = QHBoxLayout()
        row.setSpacing(14)
        self.amount = QDoubleSpinBox()
        self.amount.setRange(0.01, 1_000_000)
        self.amount.setDecimals(2)
        self.amount.setGroupSeparatorShown(True)
        self.amount.setFixedSize(130, 34)
        self.amount.setValue(499.0)
        self.pay_date = QLineEdit(datetime.now().strftime("%d.%m.%Y"))
        self.pay_date.setReadOnly(True)
        self.pay_date.setFixedSize(130, 34)
        self.pay_date.setStyleSheet(f"background: {PALETTE['surface_soft']}; color: {PALETTE['text']};")
        # Ширина оплаты подобрана так, чтобы блок помещался в 1024 px
        # без горизонтальной прокрутки и без обрезки подписей кнопок.
        self.pay_button = button("Оплатить и сформировать .pdf", "purple", width=240, height=34)
        cancel = button("Отмена", "secondary", width=160, height=34)
        cancel.clicked.connect(self.refresh)
        row.addWidget(field("Сумма к оплате, ₽", self.amount))
        row.addWidget(field("Дата оплаты", self.pay_date))
        row.addStretch(1)
        row.addWidget(self.pay_button, 0, Qt.AlignmentFlag.AlignBottom)
        row.addWidget(cancel, 0, Qt.AlignmentFlag.AlignBottom)
        box.addLayout(row)
        role = (self.api.user or {}).get("role")
        if role in ("admin", "moderator"):
            # В АРМ администратора и модератора покупка продвижения
            # недоступна: это пользовательская функция веб-кабинета.
            self.pay_button.setVisible(False)
            self.amount.setEnabled(False)
            self.payment_hint = hint(
                "Покупка продвижения выполняется пользователем в личном кабинете "
                "на сайте. В АРМ доступны тарифы и история платежей.",
                amber=True,
            )
        else:
            self.payment_hint = hint(
                "После оплаты квитанция сохраняется в папку «Документы», платёж попадает в историю.",
                green=True,
            )
        box.addWidget(self.payment_hint)
        self.pay_button.clicked.connect(self.buy_promotion)
        return frame

    # ------------------------------------------------------------- история
    def _build_history_block(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        head = QWidget()
        transparent(head)
        head_layout = QHBoxLayout(head)
        head_layout.setContentsMargins(16, 10, 12, 8)
        title = QLabel("История платежей")
        title.setObjectName("card-title")
        head_layout.addWidget(title)
        head_layout.addStretch(1)
        refresh = button("Обновить", "dark", width=100, height=26, icon="↻")
        refresh.clicked.connect(self.refresh)
        head_layout.addWidget(refresh)
        box.addWidget(head)
        self.payments = DataTable(PAYMENT_COLUMNS, row_height=40)
        self.payments.set_columns([50, 152, None, 104, 120, None, 106])
        box.addWidget(self.payments, 1)
        table_with_empty_state(self.payments, "Платежей пока нет", "Оплатите тариф выше")
        return frame

    # -------------------------------------------------------------- данные
    def refresh(self) -> None:
        try:
            listings = self.api.get("/api/listings")
            current = self.listing.currentData()
            self._listings = listings
            self.listing.blockSignals(True)
            self.listing.clear()
            for row in listings:
                label = f"#{row['listing_id']} — {row['title']}"
                self.listing.addItem(label, row["listing_id"])
                self.listing.setItemData(
                    self.listing.count() - 1, label, Qt.ItemDataRole.ToolTipRole)
            self.listing.blockSignals(False)
            if current is not None:
                index = self.listing.findData(current)
                if index >= 0:
                    self.listing.setCurrentIndex(index)
            self.listing.setToolTip(self.listing.currentText())
            self._render_listing()

            rows = self.api.get("/api/payments")
            self._fill_payments(rows)
            self.say(f"Платежей: {len(rows)}")
        except ApiError as exc:
            show_error(self, str(exc))

    def _selected_listing(self) -> dict | None:
        listing_id = self.listing.currentData()
        for row in self._listings:
            if row.get("listing_id") == listing_id:
                return row
        return None

    def _render_listing(self) -> None:
        row = self._selected_listing()
        if row is None:
            self.preview_title.setText("Нет объявлений")
            self.preview_meta.setText("")
            self.preview_price.setText("—")
            self.preview_status.hide()
            self.preview_views.setText("")
            self.preview_stamp.setText("")
            return
        self.preview_status.show()
        self.preview_title.setText(str(row.get("title", "")))
        self.preview_meta.setText(f"{row.get('category_name', '')} · {row.get('seller_name', '')}")
        self.preview_price.setText(money(row.get("price")))
        bg, fg, label = STATUS.get(str(row.get("status")), (
            PALETTE["surface_soft"], PALETTE["text_soft"], str(row.get("status"))))
        self.preview_status.set_badge(bg, fg, label)
        self.preview_views.setText(f"{row.get('views_count') or 0} просмотров")
        self.preview_stamp.setText(
            f"Создано {fmt_date(row.get('created_at'), with_time=False)} · "
            f"обновлено {fmt_date(row.get('updated_at'), with_time=False)}"
        )
        if row.get("is_promoted"):
            tariff = TARIFFS.get(str(row.get("promotion_type")), TARIFFS["premium"])
            left = days_left(row.get("promoted_until"))
            self.promotion_state.setText(f"★ {tariff[0]}")
            self.promotion_until.setText(
                f"Действует до {fmt_date(row.get('promoted_until'), with_time=False)}"
                + (f" (осталось {left} {plural(left, 'день', 'дня', 'дней')})" if left is not None else "")
            )
        else:
            self.promotion_state.setText("Продвижение не оплачено")
            self.promotion_until.setText("Доступны все три тарифа")

    def _fill_payments(self, rows: list[dict]) -> None:
        table = self.payments
        table.setRowCount(0)
        table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            table.setRowHeight(index, 40)
            cell(table, index, 0, text=str(row.get("payment_id")), payload=row, muted=True)
            cell(table, index, 1, text=str(row.get("receipt_number")), payload=row, bold=True)
            cell(table, index, 2, text=str(row.get("listing_title") or row.get("listing_id")), payload=row, muted=True)
            cell(table, index, 3, text=money(row.get("amount")), payload=row)
            cell(table, index, 4, text=fmt_date(row.get("paid_at")), payload=row, muted=True)
            cell(table, index, 5, text=str(row.get("purpose") or "—"), payload=row, muted=True)
            status = str(row.get("payment_status") or "")
            colors = {"paid": ("#DCFCE7", "#166534"), "pending": ("#FEF9C3", "#854D0E"),
                      "refunded": ("#FEE2E2", "#991B1B")}.get(status, ("#E2E8F0", "#475569"))
            label = {"paid": "Оплачен", "pending": "Ожидает", "refunded": "Возврат"}.get(status, status or "—")
            cell(table, index, 6, text=label, payload=row, pill=label, colors=colors)

    # -------------------------------------------------------------- оплата
    def buy_promotion(self) -> None:
        row = self._selected_listing()
        if row is None:
            show_error(self, "Сначала выберите объявление")
            return
        try:
            result = self.api.post(
                f"/api/listings/{row['listing_id']}/promotion",
                {"promotion_type": self._tariff},
            )
            self.refresh()
            payment_id = None
            if isinstance(result, dict):
                payment_id = result.get("payment_id")
            if payment_id:
                self._save_receipt(payment_id)
            else:
                show_info(self, "Продвижение активировано, платёж создан")
        except ApiError as exc:
            show_error(self, str(exc))

    def _save_receipt(self, payment_id: int) -> None:
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        try:
            content, name = self.api.download(f"/api/reports/receipt/{payment_id}/pdf")
        except ApiError as exc:
            show_error(self, str(exc))
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить квитанцию", name, "PDF-документ (*.pdf)")
        if not filename:
            show_info(self, "Продвижение активировано. Квитанцию можно сохранить из раздела «Отчеты».")
            return
        target = Path(filename)
        if target.suffix.lower() != ".pdf":
            target = target.with_suffix(".pdf")
        target.write_bytes(content)
        self.payment_hint.setText(f"Файл успешно сохранён: {target}")
        show_info(self, f"Продвижение активировано, квитанция сохранена:\n{target}")
