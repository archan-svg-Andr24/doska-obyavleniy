"""Справочники «Продавцы» и «Категории».

Оформление повторяет `directories_form.svg`: продавцы занимают всю ширину,
под ними «Категории» слева и форма новой категории справа.
Меню «Продавцы» и «Категории» показывают один и тот же экран — как в макетах.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..api_client import ApiClient, ApiError
from ..theme import PALETTE, fmt_date, short_name
from .common import confirm, selected_row, show_error, show_info
from .ui import (
    DataTable,
    ModalHeader,
    button,
    card,
    cell,
    divider,
    field,
    table_with_empty_state,
    transparent,
)

SELLER_HEADERS = ["ID", "ФИО / Название организации", "Телефон", "E-mail", "Объявлений", "Статус"]
CATEGORY_HEADERS = ["ID", "Название", "Описание"]


# ------------------------------------------------------------------- диалоги
class SellerDialog(QDialog):
    def __init__(self, api: ApiClient, item: dict | None, parent=None):
        super().__init__(parent)
        self.item = item or {}
        editing = bool(item)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setModal(True)
        self.setFixedWidth(460)
        self.setStyleSheet("QDialog { background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 8px; }")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = ModalHeader(
            f"Продавец (ID: {self.item.get('seller_id')})" if editing else "Новый продавец")
        header.close_button.clicked.connect(self.reject)
        root.addWidget(header)

        body = QWidget()
        transparent(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)
        root.addWidget(body)

        self.full_name = QLineEdit(str(self.item.get("full_name", "")))
        self.full_name.setFixedHeight(36)
        self.full_name.setPlaceholderText("Смирнов Алексей Викторович или ООО «ДомСтрой»")
        self.phone = QLineEdit(str(self.item.get("phone", "")))
        self.phone.setFixedHeight(36)
        self.phone.setPlaceholderText("+7 (999) 123-45-67")
        self.email = QLineEdit(str(self.item.get("email", "") or ""))
        self.email.setFixedHeight(36)
        self.email.setPlaceholderText("seller@mail.ru")

        layout.addWidget(field("ФИО или название организации", self.full_name, required=True))
        layout.addWidget(field("Телефон", self.phone, required=True))
        layout.addWidget(field("E-mail", self.email))
        layout.addWidget(divider())
        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = button("Отмена", "secondary", width=110, height=36)
        save = button("Сохранить", "success", width=110, height=36)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        layout.addLayout(footer)

    def _save(self) -> None:
        if len(self.full_name.text().strip()) < 3:
            show_error(self, "ФИО или название организации — не менее 3 символов")
            return
        digits = "".join(ch for ch in self.phone.text() if ch.isdigit())
        if not 10 <= len(digits) <= 20:
            show_error(self, "Телефон должен содержать от 10 до 20 цифр")
            return
        self.accept()

    def payload(self) -> dict:
        email = self.email.text().strip() or None
        return {
            "full_name": self.full_name.text().strip(),
            "phone": self.phone.text().strip(),
            "email": email,
        }


class CategoryDialog(QDialog):
    def __init__(self, item: dict | None, parent=None):
        super().__init__(parent)
        self.item = item or {}
        editing = bool(item)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setModal(True)
        self.setFixedWidth(460)
        self.setStyleSheet("QDialog { background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 8px; }")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        header = ModalHeader(
            f"Категория (ID: {self.item.get('category_id')})" if editing else "Новая категория")
        header.close_button.clicked.connect(self.reject)
        root.addWidget(header)

        body = QWidget()
        transparent(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(24, 18, 24, 18)
        layout.setSpacing(14)
        root.addWidget(body)

        self.name = QLineEdit(str(self.item.get("name", "")))
        self.name.setFixedHeight(36)
        self.name.setPlaceholderText("Мебель и интерьер")
        self.description = QPlainTextEdit(str(self.item.get("description") or ""))
        self.description.setFixedHeight(84)
        self.description.setPlaceholderText("Диваны, столы, шкафы и декор")
        layout.addWidget(field("Название (уникальное)", self.name, required=True))
        layout.addWidget(field("Описание", self.description))
        layout.addWidget(divider())
        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = button("Отмена", "secondary", width=110, height=36)
        save = button("Сохранить", "success", width=110, height=36)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        layout.addLayout(footer)

    def _save(self) -> None:
        if len(self.name.text().strip()) < 2:
            show_error(self, "Название категории — не менее 2 символов")
            return
        self.accept()

    def payload(self) -> dict:
        return {
            "name": self.name.text().strip(),
            "description": self.description.toPlainText().strip() or None,
        }


# -------------------------------------------------------------------- экран
class SellerView(QWidget):
    """Экран «Справочники»: продавцы сверху, категории и форма — снизу."""

    def __init__(self, api: ApiClient, status_callback, parent=None, *, categories_mode: bool = False):
        super().__init__(parent)
        self.api = api
        self.say = status_callback
        self.categories_mode = categories_mode
        role = (api.user or {}).get("role")
        self.can_delete = role == "admin"
        # Ведение справочников — функция администратора; модератор
        # работает с объявлениями, импортом и отчётами.
        self.can_manage = role == "admin"

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self._build_sellers(), 1)
        bottom = QHBoxLayout()
        bottom.setSpacing(12)
        bottom.addWidget(self._build_categories(), 2)
        form = self._build_category_form()
        form.setVisible(self.can_manage)
        bottom.addWidget(form, 1)
        layout.addLayout(bottom, 1)

    # ------------------------------------------------------------------ продавцы
    def _build_sellers(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        head = QWidget()
        transparent(head)
        head_layout = QHBoxLayout(head)
        head_layout.setContentsMargins(16, 12, 12, 10)
        head_layout.setSpacing(8)
        title = QLabel("Справочник «Продавцы»")
        title.setObjectName("card-title")
        head_layout.addWidget(title)
        head_layout.addStretch(1)
        self.seller_add = button("Добавить", "success", width=105, height=28, icon="+")
        self.seller_edit = button("Редактировать", "primary", width=118, height=28, icon="✎")
        self.seller_delete = button("Удалить", "danger", width=92, height=28, icon="🗑")
        self.seller_refresh = button("Обн.", "dark", width=76, height=28, icon="↻")
        for widget in (self.seller_add, self.seller_edit, self.seller_delete, self.seller_refresh):
            head_layout.addWidget(widget)
        box.addWidget(head)

        self.sellers = DataTable(SELLER_HEADERS)
        self.sellers.set_columns([44, None, 146, 176, 96, 96])
        self.sellers.doubleClicked.connect(lambda _i: self.edit_seller())
        self.sellers.itemSelectionChanged.connect(self._update_seller_actions)
        box.addWidget(self.sellers, 1)
        table_with_empty_state(self.sellers, "Продавцов пока нет", "Добавьте первого продавца")

        self.seller_add.clicked.connect(self.add_seller)
        self.seller_edit.clicked.connect(self.edit_seller)
        self.seller_delete.clicked.connect(self.delete_seller)
        self.seller_refresh.clicked.connect(self.refresh)
        self.seller_delete.setEnabled(False)
        self.seller_edit.setEnabled(False)
        self.seller_delete.setVisible(self.can_delete)
        self.seller_add.setVisible(self.can_manage)
        self.seller_edit.setVisible(self.can_manage)
        return frame

    # ----------------------------------------------------------------- категории
    def _build_categories(self) -> QWidget:
        frame, box = card()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        head = QWidget()
        transparent(head)
        head_layout = QHBoxLayout(head)
        head_layout.setContentsMargins(16, 12, 12, 10)
        head_layout.setSpacing(8)
        title = QLabel("Справочник «Категории»")
        title.setObjectName("card-title")
        head_layout.addWidget(title)
        head_layout.addStretch(1)
        self.category_delete = button("Удалить", "danger", width=92, height=26)
        self.category_refresh = button("Обн.", "dark", width=72, height=26, icon="↻")
        head_layout.addWidget(self.category_delete)
        head_layout.addWidget(self.category_refresh)
        box.addWidget(head)

        self.categories = DataTable(CATEGORY_HEADERS)
        self.categories.set_columns([44, 150, None])
        self.categories.doubleClicked.connect(lambda _i: self._edit_category())
        self.categories.itemSelectionChanged.connect(
            lambda: self.category_delete.setEnabled(self.can_delete and selected_row(self.categories) is not None))
        box.addWidget(self.categories, 1)
        table_with_empty_state(self.categories, "Категорий пока нет")
        self.category_delete.clicked.connect(self.delete_category)
        self.category_refresh.clicked.connect(self.refresh)
        self.category_delete.setEnabled(False)
        self.category_delete.setVisible(self.can_delete)
        return frame

    def _build_category_form(self) -> QWidget:
        frame, box = card(strong=True)
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(10)
        title = QLabel("Новая категория")
        title.setObjectName("card-title")
        box.addWidget(title)
        self.new_name = QLineEdit()
        self.new_name.setFixedHeight(32)
        self.new_name.setPlaceholderText("Мебель и интерьер")
        self.new_description = QPlainTextEdit()
        self.new_description.setFixedHeight(68)
        self.new_description.setPlaceholderText("Диваны, столы, шкафы и декор")
        box.addWidget(field("Название (уникальное)", self.new_name, required=True))
        box.addWidget(field("Описание", self.new_description))
        box.addStretch(1)
        footer = QHBoxLayout()
        footer.setSpacing(8)
        footer.addStretch(1)
        cancel = button("Отмена", "secondary", width=90, height=32)
        save = button("Сохранить", "success", width=94, height=32)
        cancel.clicked.connect(self._clear_category_form)
        save.clicked.connect(self._create_category)
        footer.addWidget(cancel)
        footer.addWidget(save)
        box.addLayout(footer)
        return frame

    # ---------------------------------------------------------------- загрузка
    def refresh(self) -> None:
        try:
            sellers = self.api.get("/api/sellers")
            categories = self.api.get("/api/categories")
        except ApiError as exc:
            show_error(self, str(exc))
            return

        # Количество объявлений рассчитывает сервер по всем статусам
        # (функция подсчёта покрыта модульными тестами).
        self.sellers.setRowCount(0)
        self.sellers.setRowCount(len(sellers))
        for index, row in enumerate(sellers):
            self.sellers.setRowHeight(index, 44)
            cell(self.sellers, index, 0, text=str(row.get("seller_id")), payload=row, muted=True)
            cell(self.sellers, index, 1, text=str(row.get("full_name")), payload=row, bold=True)
            cell(self.sellers, index, 2, text=str(row.get("phone") or "—"), payload=row, muted=True)
            cell(self.sellers, index, 3, text=str(row.get("email") or "—"), payload=row, muted=True)
            cell(self.sellers, index, 4, text=str(row.get("listings_count", 0)), payload=row, muted=True)
            active = bool(row.get("is_active", True))
            label = "Активен" if active else "Архив"
            colors = ("#DCFCE7", "#166534") if active else ("#E2E8F0", "#475569")
            cell(self.sellers, index, 5, text=label, payload=row, pill=label, colors=colors)

        self.categories.setRowCount(0)
        self.categories.setRowCount(len(categories))
        for index, row in enumerate(categories):
            self.categories.setRowHeight(index, 44)
            cell(self.categories, index, 0, text=str(row.get("category_id")), payload=row, muted=True)
            cell(self.categories, index, 1, text=str(row.get("name")), payload=row, bold=True)
            cell(self.categories, index, 2, text=str(row.get("description") or "—"), payload=row, muted=True)

        self._update_seller_actions()
        self.say(f"Продавцов: {len(sellers)} | Категорий: {len(categories)}")

    # ------------------------------------------------------------ продавцы CRUD
    def _update_seller_actions(self) -> None:
        has = selected_row(self.sellers) is not None
        self.seller_edit.setEnabled(has)
        self.seller_delete.setEnabled(has and self.can_delete)

    def add_seller(self) -> None:
        dialog = SellerDialog(self.api, None, self)
        if dialog.exec():
            try:
                self.api.post("/api/sellers", dialog.payload())
                show_info(self, "Продавец добавлен")
                self.refresh()
            except ApiError as exc:
                show_error(self, str(exc))

    def edit_seller(self) -> None:
        item = selected_row(self.sellers)
        if item is None:
            show_error(self, "Выберите продавца")
            return
        dialog = SellerDialog(self.api, item, self)
        if dialog.exec():
            try:
                self.api.put(f"/api/sellers/{item['seller_id']}", dialog.payload())
                show_info(self, "Данные продавца обновлены")
                self.refresh()
            except ApiError as exc:
                show_error(self, str(exc))

    def delete_seller(self) -> None:
        item = selected_row(self.sellers)
        if item is None:
            show_error(self, "Выберите продавца")
            return
        if not confirm(self, f"Удалить продавца «{short_name(item.get('full_name'))}»?"):
            return
        try:
            self.api.delete(f"/api/sellers/{item['seller_id']}")
            self.refresh()
        except ApiError as exc:
            show_error(self, str(exc))

    # ---------------------------------------------------------- категории CRUD
    def _clear_category_form(self) -> None:
        self.new_name.clear()
        self.new_description.clear()

    def _create_category(self) -> None:
        name = self.new_name.text().strip()
        if len(name) < 2:
            show_error(self, "Название категории — не менее 2 символов")
            return
        payload = {"name": name, "description": self.new_description.toPlainText().strip() or None}
        try:
            self.api.post("/api/categories", payload)
            self._clear_category_form()
            self.refresh()
        except ApiError as exc:
            show_error(self, str(exc))

    def _edit_category(self) -> None:
        item = selected_row(self.categories)
        if item is None:
            return
        dialog = CategoryDialog(item, self)
        if dialog.exec():
            try:
                self.api.put(f"/api/categories/{item['category_id']}", dialog.payload())
                show_info(self, "Категория обновлена")
                self.refresh()
            except ApiError as exc:
                show_error(self, str(exc))

    def delete_category(self) -> None:
        item = selected_row(self.categories)
        if item is None:
            show_error(self, "Выберите категорию")
            return
        if not confirm(self, f"Удалить категорию «{item.get('name')}»?\n"
                             "Категории, на которые ссылаются объявления, удалить нельзя."):
            return
        try:
            self.api.delete(f"/api/categories/{item['category_id']}")
            self.refresh()
        except ApiError as exc:
            show_error(self, str(exc))
