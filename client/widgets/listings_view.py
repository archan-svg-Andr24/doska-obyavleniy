"""Раздел «Объявления»: список, карточка записи, форма редактирования.

Оформление повторяет макеты `main_window.svg`, `listing_card.svg`
и `edit_form.svg`: карточки с цветной полосой, бейджи-«пилюли»,
панель фильтров и быстрая модерация прямо в строке таблицы.
"""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import (
    PALETTE,
    STATUS,
    TARIFFS,
    days_left,
    fmt_date,
    initials,
    money,
    money_plain,
    plural,
    short_name,
)
from .common import confirm, fill_combo, selected_row, show_error, show_info
from .ui import (
    DataTable,
    ModalHeader,
    Pill,
    avatar,
    button,
    card,
    cell,
    divider,
    field,
    hint,
    panel,
    table_with_empty_state,
    transparent,
)

COLUMNS = ["ID", "Название", "Категория", "Цена", "Продавец", "Статус", "", "Дата создания"]
COL_MODERATE = 6

STATUS_ORDER = ("pending", "published", "hidden", "rejected")


# --------------------------------------------------------------- мини-кнопки
class ActionGlyph(QPushButton):
    """Маленькая кнопка «✔» / «✖» в строке таблицы."""

    def __init__(self, glyph: str, color: str, tooltip: str, parent=None):
        super().__init__(glyph, parent)
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tooltip)
        self.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; color: {color};"
            f" font-size: 15px; font-weight: bold; padding: 0; }}"
            f"QPushButton:hover {{ background: #FFFFFF; border-radius: 4px; }}"
        )


class ModerationActions(QWidget):
    """Пара быстрых действий модерации в строке списка."""

    approve = Signal()
    reject = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        transparent(self)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 0, 0, 0)
        layout.setSpacing(0)
        self.ok = ActionGlyph("✔", PALETTE["success_dark"], "Опубликовать")
        self.no = ActionGlyph("✖", PALETTE["danger"], "Скрыть")
        self.ok.clicked.connect(self.approve.emit)
        self.no.clicked.connect(self.reject.emit)
        layout.addWidget(self.ok)
        layout.addWidget(self.no)
        layout.addStretch(1)


# --------------------------------------------------------- карточка объявления
class ListingCardDialog(QDialog):
    """Карточка объявления по макету `listing_card.svg`."""

    def __init__(self, api: ApiClient, item: dict, *, can_edit: bool, can_moderate: bool,
                 parent=None, on_changed=None):
        super().__init__(parent)
        self.api = api
        self.item = item
        self.on_changed = on_changed
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setModal(True)
        self.setFixedWidth(560)
        self.setStyleSheet("QDialog { background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 8px; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = ModalHeader(f"Карточка объявления (ID: {item.get('listing_id')})")
        header.close_button.clicked.connect(self.reject)
        root.addWidget(header)

        body = QWidget()
        transparent(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 18, 24, 20)
        layout.setSpacing(0)
        root.addWidget(body)

        # Заголовок, цена и бейджи
        title = QLabel(str(item.get("title", "")))
        title.setWordWrap(True)
        title.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 19px; font-weight: bold;")
        price = QLabel(money(item.get("price")))
        price.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 24px; font-weight: bold;")
        badges = QHBoxLayout()
        badges.setSpacing(6)
        status_bg, status_fg, status_text = STATUS.get(str(item.get("status")), (
            PALETTE["surface_soft"], PALETTE["text_soft"], str(item.get("status"))))
        badges.addWidget(Pill(status_text, status_bg, status_fg, padding=12))
        if item.get("is_promoted"):
            tariff = TARIFFS.get(str(item.get("promotion_type")), TARIFFS["premium"])
            level = int(item.get("promotion_level") or 0)
            mark = {3: "★", 2: "↑", 1: "◆"}.get(level, "★")
            badges.addWidget(Pill(f"{mark} {tariff[0].upper()}", PALETTE["purple_soft"], PALETTE["purple"], padding=12))
        badges.addStretch(1)

        layout.addWidget(title)
        layout.addSpacing(6)
        price_row = QHBoxLayout()
        price_row.setSpacing(12)
        price_row.addWidget(price)
        price_row.addStretch(1)
        price_row.addLayout(badges)
        layout.addLayout(price_row)
        layout.addSpacing(18)

        # Характеристики
        specs, specs_layout = panel(PALETTE["bg"], "card-soft")
        grid = QGridLayout()
        grid.setContentsMargins(16, 14, 16, 14)
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(14)
        specs_layout.addLayout(grid)
        pairs = [
            ("Категория", str(item.get("category_name", "—"))),
            ("Телефон", str(item.get("seller_phone") or "—")),
            ("Продавец", str(item.get("seller_name", "—"))),
            ("Дата публикации", fmt_date(item.get("created_at"))),
            ("Просмотры", str(item.get("views_count") or 0)),
            ("Продвижение действует до", fmt_date(item.get("promoted_until"), with_time=False)),
        ]
        for index, (caption_text, value) in enumerate(pairs):
            row, column = divmod(index, 2)
            block = QVBoxLayout()
            block.setSpacing(2)
            key = QLabel(caption_text)
            key.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11.5px;")
            value_label = QLabel(value)
            is_phone = caption_text == "Телефон"
            value_label.setStyleSheet(
                f"color: {PALETTE['primary'] if is_phone else PALETTE['ink']}; font-size: 13px;"
                + (" font-weight: bold;" if is_phone else "")
            )
            value_label.setWordWrap(True)
            block.addWidget(key)
            block.addWidget(value_label)
            grid.addLayout(block, row, column)
            grid.setColumnStretch(column, 1)
        layout.addWidget(specs)
        layout.addSpacing(14)

        # Описание
        caption = QLabel("Описание")
        caption.setStyleSheet(f"color: {PALETTE['text']}; font-size: 13px; font-weight: bold;")
        layout.addWidget(caption)
        layout.addSpacing(6)
        description, description_layout = panel(PALETTE["surface"], "card")
        description.setMinimumHeight(104)
        text = QLabel(str(item.get("description") or "—"))
        text.setWordWrap(True)
        text.setStyleSheet(f"color: {PALETTE['text_soft']}; font-size: 12.5px;")
        text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        description_layout.addWidget(text)
        description_layout.addStretch(1)
        stamp = QLabel(
            f"Опубликовано {fmt_date(item.get('created_at'), with_time=False)} · "
            f"изменено {fmt_date(item.get('updated_at'), with_time=False)}"
        )
        stamp.setStyleSheet(f"color: {PALETTE['faint']}; font-size: 11px;")
        description_layout.addWidget(stamp)
        layout.addWidget(description)
        layout.addSpacing(14)

        # Карточка продавца
        seller, seller_layout = panel(PALETTE["teal_soft"], "panel-teal", padding=12)
        seller_row = QHBoxLayout()
        seller_row.setSpacing(12)
        seller_row.addWidget(avatar(initials(item.get("seller_name")), size=40, bg=PALETTE["teal"]))
        seller_info = QVBoxLayout()
        seller_info.setSpacing(2)
        seller_name = QLabel(str(item.get("seller_name", "—")))
        seller_name.setStyleSheet(f"color: {PALETTE['ink']}; font-size: 13px; font-weight: bold;")
        contacts = " · ".join(
            part for part in (item.get("seller_phone"), item.get("seller_email")) if part
        ) or "Контакты не указаны"
        seller_contacts = QLabel(contacts)
        seller_contacts.setStyleSheet(f"color: {PALETTE['text_soft']}; font-size: 11.5px;")
        seller_note = QLabel(f"{item.get('views_count') or 0} просмотров · продавец активен")
        seller_note.setStyleSheet(f"color: {PALETTE['teal']}; font-size: 11px;")
        seller_info.addWidget(seller_name)
        seller_info.addWidget(seller_contacts)
        seller_info.addWidget(seller_note)
        seller_row.addLayout(seller_info, 1)
        seller_row.addWidget(button("Профиль", "dark", width=74, height=26))
        seller_layout.addLayout(seller_row)
        seller_layout.setSpacing(0)
        layout.addWidget(seller)
        layout.addSpacing(16)

        layout.addWidget(divider())
        layout.addSpacing(14)

        # Действия
        actions = QHBoxLayout()
        actions.setSpacing(10)
        call = button("Позвонить", "success", width=152, height=40)
        call.setEnabled(bool(item.get("seller_phone")))
        promote = button("Продвинуть", "purple", width=140, height=40)
        edit = button("Изменить", "primary", width=200, height=40)
        # В АРМ администратора и модератора пользовательские действия
        # создания, редактирования и продвижения объявлений недоступны.
        edit.setVisible(can_edit)
        promote.setVisible(can_edit)
        actions.addWidget(call)
        actions.addWidget(promote)
        actions.addWidget(edit)
        actions.addStretch(1)
        layout.addLayout(actions)
        layout.addSpacing(14)

        secondary = QHBoxLayout()
        secondary.setSpacing(18)
        hide_button = QPushButton("Скрыть объявление")
        hide_button.setObjectName("btn-link")
        hide_button.setCursor(Qt.CursorShape.PointingHandCursor)
        hide_button.setEnabled(can_moderate and item.get("status") != "hidden")
        docx_button = QPushButton("Карточка .docx")
        docx_button.setObjectName("btn-link")
        docx_button.setCursor(Qt.CursorShape.PointingHandCursor)
        close_button = QPushButton("Закрыть")
        close_button.setObjectName("btn-link")
        close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        secondary.addWidget(hide_button)
        secondary.addWidget(docx_button)
        secondary.addStretch(1)
        secondary.addWidget(close_button)
        layout.addLayout(secondary)

        call.clicked.connect(self._call)
        promote.clicked.connect(self._promote)
        edit.clicked.connect(self._edit)
        hide_button.clicked.connect(lambda: self._moderate("hidden"))
        docx_button.clicked.connect(self._save_docx)
        close_button.clicked.connect(self.reject)
        self._can_edit = can_edit

    # ------------------------------------------------------------------ действия
    def _call(self) -> None:
        phone = str(self.item.get("seller_phone") or "")
        if phone:
            from PySide6.QtGui import QGuiApplication

            QGuiApplication.clipboard().setText(phone)
            show_info(self, f"Телефон {phone} скопирован в буфер обмена", title="Контакт")

    def _promote(self) -> None:
        self.accept()
        parent = self.parent()
        if parent is not None and hasattr(parent, "open_promotion"):
            parent.open_promotion(self.item)

    def _edit(self) -> None:
        dialog = ListingDialog(self.api, self.item, can_moderate=self._can_edit, parent=self)
        if dialog.exec():
            try:
                self.api.put(f"/api/listings/{self.item['listing_id']}", dialog.payload())
                show_info(self, "Объявление обновлено")
                if self.on_changed:
                    self.on_changed()
            except ApiError as exc:
                show_error(self, str(exc))

    def _moderate(self, status: str) -> None:
        try:
            self.api.post(f"/api/listings/{self.item['listing_id']}/moderate", {"status": status})
            if self.on_changed:
                self.on_changed()
            self.accept()
        except ApiError as exc:
            show_error(self, str(exc))

    def _save_docx(self) -> None:
        from pathlib import Path

        from PySide6.QtWidgets import QFileDialog

        try:
            content, name = self.api.download(f"/api/reports/listing/{self.item['listing_id']}/docx")
        except ApiError as exc:
            show_error(self, str(exc))
            return
        filename, _ = QFileDialog.getSaveFileName(
            self, "Сохранить карточку", name, "Документ Word (*.docx)")
        if not filename:
            return
        target = Path(filename)
        if target.suffix.lower() != ".docx":
            target = target.with_suffix(".docx")
        target.write_bytes(content)
        show_info(self, f"Файл сохранён: {target}")


# ------------------------------------------------------------ форма объявления
class ListingDialog(QDialog):
    """Форма добавления/редактирования по макету `edit_form.svg`."""

    def __init__(self, api: ApiClient, item: dict | None, can_moderate: bool, parent=None):
        super().__init__(parent)
        self.api = api
        self.item = item or {}
        editing = bool(item)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setModal(True)
        self.setFixedWidth(560)
        self.setStyleSheet("QDialog { background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 8px; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = ModalHeader(
            f"Редактирование объявления (ID: {self.item.get('listing_id')})" if editing
            else "Новое объявление"
        )
        header.close_button.clicked.connect(self.reject)
        root.addWidget(header)

        body = QWidget()
        transparent(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)
        root.addWidget(body)

        # Название со счётчиком символов
        self.title_edit = QLineEdit(str(self.item.get("title", "")))
        self.title_edit.setMaxLength(200)
        self.title_edit.setFixedHeight(36)
        self.counter = QLabel()
        self.counter.setStyleSheet(f"color: {PALETTE['muted']}; font-size: 11px;")
        self.title_edit.textChanged.connect(self._update_counter)
        title_block = QWidget()
        transparent(title_block)
        title_box = QVBoxLayout(title_block)
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(5)
        title_row = QHBoxLayout()
        title_row.setContentsMargins(0, 0, 0, 0)
        caption = QLabel("Название <span style='color:#DC2626'>*</span>")
        caption.setTextFormat(Qt.TextFormat.RichText)
        caption.setObjectName("form-label")
        title_row.addWidget(caption)
        title_row.addStretch(1)
        title_row.addWidget(self.counter)
        title_box.addLayout(title_row)
        title_box.addWidget(self.title_edit)
        layout.addWidget(title_block)

        # Описание
        self.description = QPlainTextEdit(str(self.item.get("description", "")))
        self.description.setFixedHeight(96)
        self.description.setPlaceholderText("Состояние, комплект, особенности — не менее 10 символов")
        layout.addWidget(field("Описание", self.description, required=True))

        # Категория и цена
        self.category = QComboBox()
        self.category.setFixedHeight(36)
        self.price = QDoubleSpinBox()
        self.price.setRange(0.01, 1_000_000_000)
        self.price.setDecimals(2)
        self.price.setGroupSeparatorShown(True)
        self.price.setFixedHeight(36)
        self.price.setValue(float(self.item.get("price") or 0) or 1.0)
        columns = QHBoxLayout()
        columns.setSpacing(12)
        columns.addWidget(field("Категория", self.category, required=True), 1)
        columns.addWidget(field("Цена (руб.)", self.price, required=True), 1)
        layout.addLayout(columns)

        # Продавец и статус
        self.seller = QComboBox()
        self.seller.setFixedHeight(36)
        self.status = QComboBox()
        self.status.setFixedHeight(36)
        for value in STATUS_ORDER:
            self.status.addItem(STATUS[value][2], value)
        self.status.setEnabled(can_moderate)
        columns2 = QHBoxLayout()
        columns2.setSpacing(12)
        columns2.addWidget(field("Продавец", self.seller, required=True), 1)
        columns2.addWidget(field("Статус модерации", self.status), 1)
        layout.addLayout(columns2)

        self._load_references()
        if self.item:
            self.category.setCurrentIndex(max(0, self.category.findData(self.item.get("category_id"))))
            self.seller.setCurrentIndex(max(0, self.seller.findData(self.item.get("seller_id"))))
            self.status.setCurrentIndex(max(0, self.status.findData(self.item.get("status"))))
        self._update_counter()

        layout.addSpacing(2)
        layout.addWidget(divider())
        layout.addSpacing(2)
        footer = QHBoxLayout()
        footer.setSpacing(10)
        footer.addStretch(1)
        cancel = button("Отмена", "secondary", width=110, height=36)
        save = button("Сохранить", "success", width=110, height=36)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        layout.addLayout(footer)

    def _load_references(self) -> None:
        try:
            fill_combo(self.category, self.api.get("/api/categories"), "name", "category_id")
            fill_combo(self.seller, self.api.get("/api/sellers"), "full_name", "seller_id")
        except ApiError as exc:
            show_error(self, str(exc))

    def _update_counter(self) -> None:
        self.counter.setText(f"{len(self.title_edit.text())} / 200 симв.")

    def _save(self) -> None:
        if len(self.title_edit.text().strip()) < 3:
            show_error(self, "Название должно содержать не менее 3 символов")
            return
        if len(self.description.toPlainText().strip()) < 10:
            show_error(self, "Описание должно содержать не менее 10 символов")
            return
        self.accept()

    def payload(self) -> dict:
        data = {
            "title": self.title_edit.text().strip(),
            "description": self.description.toPlainText().strip(),
            "price": self.price.value(),
            "category_id": self.category.currentData(),
            "seller_id": self.seller.currentData(),
        }
        if self.status.isEnabled():
            data["status"] = self.status.currentData()
        return data


# ----------------------------------------------------------------- сам раздел
class ListingsView(QWidget):
    def __init__(self, api: ApiClient, status_callback, parent=None):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        role = (api.user or {}).get("role")
        self.can_moderate = role in ("admin", "moderator")
        # Десктоп — рабочее место администратора и модератора: создание и
        # редактирование объявлений выполняет пользователь в веб-версии.
        self.can_edit = False
        self.can_delete = role == "admin"
        self._rows: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # Панель инструментов
        toolbar_card, toolbar_layout = card()
        toolbar_layout.setContentsMargins(13, 10, 13, 10)
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        self.add_button = button("Добавить", "success", width=115, height=32, icon="+")
        self.edit_button = button("Редактировать", "primary", width=130, height=32, icon="✎")
        self.delete_button = button("Удалить", "danger", width=110, height=32, icon="🗑")
        self.refresh_button = button("Обновить", "dark", width=108, height=32, icon="↻")
        for widget in (self.add_button, self.edit_button, self.delete_button):
            toolbar.addWidget(widget)
        toolbar.addStretch(1)
        toolbar.addWidget(self.refresh_button)
        toolbar_layout.addLayout(toolbar)
        layout.addWidget(toolbar_card)

        # Фильтры
        filters_card, filters_layout = card()
        filters_layout.setContentsMargins(13, 8, 13, 10)
        self.category_filter = QComboBox()
        self.category_filter.setFixedHeight(30)
        self.category_filter.setMinimumWidth(150)
        self.price_from = QDoubleSpinBox()
        self.price_to = QDoubleSpinBox()
        for spin, value in ((self.price_from, 0.0), (self.price_to, 1_000_000_000.0)):
            spin.setRange(0, 1_000_000_000)
            spin.setDecimals(2)
            spin.setGroupSeparatorShown(True)
            spin.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
            spin.setFixedHeight(30)
            spin.setMinimumWidth(118)
            spin.setValue(value)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск по названию и описанию")
        self.search.setToolTip("Поиск по названию и описанию")
        self.search.setFixedHeight(30)
        self.search.setClearButtonEnabled(True)
        apply_button = button("Применить фильтр", "primary", width=145, height=30)
        reset_button = button("Сбросить фильтр", "secondary", width=135, height=30)

        filters = QHBoxLayout()
        filters.setSpacing(10)
        filters.addLayout(self._labeled("Категория", self.category_filter), 2)
        filters.addLayout(self._labeled("Цена от (руб.)", self.price_from), 2)
        filters.addLayout(self._labeled("Цена до (руб.)", self.price_to), 2)
        filters.addLayout(self._labeled("Поиск", self.search), 3)
        filters.addWidget(apply_button, 0, Qt.AlignmentFlag.AlignBottom)
        filters.addWidget(reset_button, 0, Qt.AlignmentFlag.AlignBottom)
        filters_layout.addLayout(filters)
        layout.addWidget(filters_card)

        # Таблица
        table_card, table_layout = card()
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(0)
        self.table = DataTable(COLUMNS)
        # «Название» тянется; фиксированные колонки оставлены минимально
        # достаточными, чтобы при 1024 px поиск и карточки не обрезались.
        self.table.set_columns([44, None, 100, 96, 126, 110, 56, 124])
        self.table.doubleClicked.connect(lambda _index: self.open_card())
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._context_menu)
        self.table.itemSelectionChanged.connect(self._update_actions)
        table_layout.addWidget(self.table)
        table_with_empty_state(
            self.table,
            "Объявлений пока нет",
            "Нажмите «Добавить» или загрузите файл в разделе «Импорт данных»",
        )
        layout.addWidget(table_card, 1)

        self.add_button.setVisible(self.can_edit)
        self.edit_button.setVisible(self.can_edit)
        self.add_button.clicked.connect(self.add)
        self.edit_button.clicked.connect(self.edit)
        self.delete_button.clicked.connect(self.delete)
        self.refresh_button.clicked.connect(self.refresh)
        apply_button.clicked.connect(self.refresh)
        reset_button.clicked.connect(self.reset_filters)
        self.search.returnPressed.connect(self.refresh)
        self.category_filter.currentIndexChanged.connect(self.refresh)

        self.delete_button.setEnabled(False)
        self.edit_button.setEnabled(False)
        self.add_button.setEnabled(self.can_edit)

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

    # ------------------------------------------------------------------- данные
    def refresh(self) -> None:
        try:
            categories = self.api.get("/api/categories")
            current = self.category_filter.currentData()
            fill_combo(self.category_filter, categories, "name", "category_id", all_label="Все категории")
            if current is not None:
                self.category_filter.blockSignals(True)
                self.category_filter.setCurrentIndex(max(0, self.category_filter.findData(current)))
                self.category_filter.blockSignals(False)
            self.category_filter.setToolTip(self.category_filter.currentText())
            rows = self.api.get(
                "/api/listings",
                category_id=self.category_filter.currentData(),
                price_from=self.price_from.value() or None,
                price_to=self.price_to.value() or None,
                query=self.search.text().strip() or None,
            )
            self._rows = rows
            self._fill(rows)
            word = plural(len(rows), "объявление", "объявления", "объявлений")
            self.say(f"Записей в списке: {len(rows)} {word}")
        except ApiError as exc:
            show_error(self, str(exc))

    def _fill(self, rows: list[dict]) -> None:
        table = self.table
        table.setRowCount(0)
        table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            table.setRowHeight(index, 44)
            # Иерархия продвижения: премиум и топ меняют позицию,
            # выделение цветом оставляет строку на месте, но подсвечивает её.
            level = int(row.get("promotion_level") or 0)
            if not level and row.get("is_promoted"):
                level = {"premium": 3, "top": 2, "highlight": 1}.get(str(row.get("promotion_type")), 0)
            tint = {3: "#F5F3FF", 2: "#EFF6FF", 1: "#FFFBEB"}.get(level)
            mark = {3: "★ ", 2: "↑ ", 1: "◆ "}.get(level, "")
            cell(table, index, 0, text=str(row.get("listing_id")), payload=row, muted=True, tint=tint)
            cell(table, index, 1, text=mark + str(row.get("title")), payload=row,
                 bold=True, tint=tint)
            cell(table, index, 2, text=str(row.get("category_name", "")), payload=row,
                 muted=True, tint=tint)
            cell(table, index, 3, text=money(row.get("price")), payload=row,
                 align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, bold=True,
                 two_line=None, tint=tint)
            cell(table, index, 4, text=short_name(row.get("seller_name")), payload=row,
                 muted=True, tint=tint)
            bg, fg, label = STATUS.get(str(row.get("status")), (
                PALETTE["surface_soft"], PALETTE["text_soft"], str(row.get("status"))))
            cell(table, index, 5, text=label, payload=row, pill=label, colors=(bg, fg))
            cell(table, index, 7, text=fmt_date(row.get("created_at")), payload=row, muted=True)

            if self.can_moderate:
                actions = ModerationActions(table)
                listing_id = row.get("listing_id")
                actions.approve.connect(lambda _=False, i=listing_id: self._quick_moderate(i, "published"))
                actions.reject.connect(lambda _=False, i=listing_id: self._quick_moderate(i, "hidden"))
                if row.get("status") == "published":
                    actions.ok.setEnabled(False)
                    actions.ok.setStyleSheet(actions.ok.styleSheet() + "color: #94A3B8;")
                table.setCellWidget(index, COL_MODERATE, actions)
            else:
                cell(table, index, COL_MODERATE, text="", payload=row)

    def reset_filters(self) -> None:
        self.category_filter.blockSignals(True)
        self.category_filter.setCurrentIndex(0)
        self.category_filter.blockSignals(False)
        self.price_from.setValue(0)
        self.price_to.setValue(1_000_000_000)
        self.search.clear()
        self.refresh()

    def _update_actions(self) -> None:
        has_selection = selected_row(self.table) is not None
        self.edit_button.setEnabled(has_selection and self.can_edit)
        self.delete_button.setEnabled(has_selection and self.can_delete)

    def _selected(self) -> dict | None:
        item = selected_row(self.table)
        if item is None:
            show_error(self, "Сначала выберите объявление в списке")
        return item

    # ----------------------------------------------------------------- действия
    def add(self) -> None:
        dialog = ListingDialog(self.api, None, self.can_moderate, self)
        if dialog.exec():
            try:
                self.api.post("/api/listings", dialog.payload())
                show_info(self, "Объявление создано")
                self.refresh()
            except ApiError as exc:
                show_error(self, str(exc))

    def edit(self) -> None:
        item = self._selected()
        if item is None:
            return
        dialog = ListingDialog(self.api, item, self.can_moderate, self)
        if dialog.exec():
            try:
                self.api.put(f"/api/listings/{item['listing_id']}", dialog.payload())
                show_info(self, "Объявление обновлено")
                self.refresh()
            except ApiError as exc:
                show_error(self, str(exc))

    def delete(self) -> None:
        item = self._selected()
        if item is None:
            return
        if not confirm(self, f"Удалить объявление «{item.get('title')}»?\nДействие необратимо."):
            return
        try:
            self.api.delete(f"/api/listings/{item['listing_id']}")
            self.refresh()
        except ApiError as exc:
            show_error(self, str(exc))

    def moderate(self, status: str) -> None:
        item = self._selected()
        if item is None:
            return
        self._send_moderation(item["listing_id"], status)

    def _quick_moderate(self, listing_id: int, status: str) -> None:
        self._send_moderation(listing_id, status)

    def _send_moderation(self, listing_id: int, status: str) -> None:
        try:
            self.api.post(f"/api/listings/{listing_id}/moderate", {"status": status})
            self.refresh()
        except ApiError as exc:
            show_error(self, str(exc))

    def open_card(self) -> None:
        item = self._selected()
        if item is None:
            return
        dialog = ListingCardDialog(
            self.api, item, can_edit=self.can_edit, can_moderate=self.can_moderate,
            parent=self, on_changed=self.refresh,
        )
        dialog.exec()

    def open_promotion(self, item: dict) -> None:
        window = self.window()
        if hasattr(window, "open_promotion"):
            window.open_promotion(item)

    # -------------------------------------------------------------- контекст
    def _context_menu(self, position) -> None:
        from PySide6.QtWidgets import QMenu

        if self._selected() is None:
            return
        menu = QMenu(self)
        menu.addAction("Открыть карточку", self.open_card)
        menu.addAction("Редактировать", self.edit).setEnabled(self.can_edit)
        menu.addSeparator()
        publish = menu.addAction("Опубликовать", lambda: self.moderate("published"))
        publish.setEnabled(self.can_moderate)
        hide = menu.addAction("Скрыть", lambda: self.moderate("hidden"))
        hide.setEnabled(self.can_moderate)
        menu.addSeparator()
        menu.addAction("Удалить", self.delete).setEnabled(self.can_delete)
        menu.exec(self.table.viewport().mapToGlobal(position))
