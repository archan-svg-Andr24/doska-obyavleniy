"""Единая тема оформления клиента.

Стили повторяют макеты папки `figma-проектирование интерфейсов`:
тёмная шапка, светлый фон, белые карточки со скруглением 6 px,
кнопки-действия четырёх цветов, таблицы с горизонтальными линиями
и статусы в виде «пилюль».
"""
from __future__ import annotations

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QPushButton, QWidget

APP_STYLE = """
/* ------------------------------------------------------------------ база */
* { font-family: Arial, "Segoe UI", sans-serif; }

QWidget { color: #1E293B; font-size: 12px; }
QMainWindow, QWidget#central, QWidget#page { background: #F8FAFC; }
QDialog { background: #FFFFFF; }
QToolTip {
    background: #1E293B; color: #FFFFFF; border: none;
    padding: 5px 8px; border-radius: 4px;
}

/* ------------------------------------------------------ шапка главного окна */
QWidget#header { background: #1E293B; border: none; }
QLabel#logo {
    background: #2563EB; color: #FFFFFF; font-size: 16px; font-weight: bold;
    border-radius: 6px;
}
QLabel#app-title { color: #FFFFFF; font-size: 18px; font-weight: bold; }
QLabel#user-name { color: #F8FAFC; font-size: 12px; font-weight: bold; }
QLabel#user-role { color: #94A3B8; font-size: 11px; }
QPushButton#logout {
    background: #334155; color: #FFFFFF; border: 1px solid #475569;
    border-radius: 6px; font-size: 12px; padding: 0;
}
QPushButton#logout:hover { background: #3E4C61; border-color: #64748B; }

/* ------------------------------------------------------------- боковое меню */
QListWidget#menu {
    background: #FFFFFF; border: none;
    border-right: 1px solid #E2E8F0;
    padding: 8px 0; outline: 0;
}
QListWidget#menu::item {
    color: #475569; font-size: 14px;
    padding-left: 28px; border-left: 4px solid transparent;
    height: 45px;
}
QListWidget#menu::item:hover { background: #F8FAFC; }
QListWidget#menu::item:selected {
    background: #EFF6FF; color: #2563EB; font-weight: bold;
    border-left: 4px solid #2563EB;
}

/* ------------------------------------------------------------ заголовки */
QLabel#section-title { color: #0F172A; font-size: 20px; font-weight: bold; }
QLabel#section-subtitle { color: #64748B; font-size: 12px; }
QLabel#card-title { color: #0F172A; font-size: 15px; font-weight: bold; }
QLabel#card-subtitle { color: #64748B; font-size: 12px; }
QLabel#field-label { color: #64748B; font-size: 11px; }
QLabel#form-label { color: #1E293B; font-size: 13px; font-weight: bold; }
QLabel#hint { color: #64748B; font-size: 11.5px; }
QLabel#hint-amber { color: #854D0E; font-size: 11.5px; }
QLabel#hint-green { color: #166534; font-size: 11.5px; font-weight: bold; }

/* ------------------------------------------------------------------ карточки */
QFrame#card {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 6px;
}
QFrame#card-strong { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px; }
QFrame#card-soft { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; }
QFrame#panel-purple { background: #F5F3FF; border: 1px solid #DDD6FE; border-radius: 6px; }
QFrame#panel-teal { background: #F0FDFA; border: 1px solid #99F6E4; border-radius: 6px; }
QFrame#panel-amber { background: #FEF3C7; border: 1px solid #F59E0B; border-radius: 6px; }
QFrame#panel-green { background: #DCFCE7; border: 1px solid #86EFAC; border-radius: 4px; }
QFrame#panel-red { background: #FEF2F2; border: 1px solid #FCA5A5; border-radius: 4px; }
QFrame#divider { background: #E2E8F0; border: none; }

/* ------------------------------------------------------------------- кнопки */
QPushButton#btn-primary, QPushButton#btn-success, QPushButton#btn-danger,
QPushButton#btn-purple, QPushButton#btn-secondary, QPushButton#btn-dark,
QPushButton#btn-amber {
    color: #FFFFFF; border: none; border-radius: 4px;
    padding: 7px 14px; font-size: 12px; font-weight: bold; min-height: 18px;
}
QPushButton#btn-primary { background: #2563EB; }
QPushButton#btn-primary:hover { background: #1D4ED8; }
QPushButton#btn-primary:pressed { background: #1E40AF; }
QPushButton#btn-success { background: #16A34A; }
QPushButton#btn-success:hover { background: #15803D; }
QPushButton#btn-danger { background: #DC2626; }
QPushButton#btn-danger:hover { background: #B91C1C; }
QPushButton#btn-purple { background: #7C3AED; }
QPushButton#btn-purple:hover { background: #6D28D9; }
QPushButton#btn-dark { background: #64748B; }
QPushButton#btn-dark:hover { background: #475569; }
QPushButton#btn-amber { background: #FEF3C7; color: #854D0E; border: 1px solid #F59E0B; }
QPushButton#btn-amber:hover { background: #FDE68A; }
QPushButton#btn-secondary {
    background: #E2E8F0; color: #334155; font-weight: bold;
}
QPushButton#btn-secondary:hover { background: #CBD5E1; }
QPushButton:disabled {
    background: #EFF1F5; color: #A3AEBF; border: 1px solid #E2E8F0;
}
QPushButton#btn-link {
    background: transparent; border: none; color: #2563EB;
    font-size: 12px; font-weight: bold; padding: 2px 4px;
}
QPushButton#btn-link:hover { color: #1D4ED8; text-decoration: underline; }
QPushButton#dialog-close {
    background: #334155; color: #94A3B8; border: 1px solid #475569;
    border-radius: 6px; font-size: 15px; font-weight: bold; padding: 0;
}
QPushButton#dialog-close:hover { color: #FFFFFF; border-color: #64748B; }

/* --------------------------------------------------------------- поля ввода */
QLineEdit, QDoubleSpinBox, QSpinBox, QComboBox, QDateEdit, QPlainTextEdit, QTextEdit {
    background: #F8FAFC; color: #0F172A;
    border: 1px solid #CBD5E1; border-radius: 4px;
    padding: 5px 8px; min-height: 22px;
    selection-background-color: #DBEAFE; selection-color: #0F172A;
}
QLineEdit:hover, QDoubleSpinBox:hover, QSpinBox:hover, QComboBox:hover {
    border-color: #94A3B8;
}
QLineEdit:focus, QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus,
QPlainTextEdit:focus, QTextEdit:focus { border: 1px solid #2563EB; }
QLineEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled {
    background: #F1F5F9; color: #94A3B8;
}
QComboBox::drop-down { border: none; width: 22px; }
QComboBox::down-arrow {
    image: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 5px solid #64748B;
}
QComboBox QAbstractItemView {
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 4px;
    padding: 4px; outline: 0;
    selection-background-color: #EFF6FF; selection-color: #2563EB;
}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QSpinBox::up-button, QSpinBox::down-button {
    width: 16px; border: none; background: transparent;
}
QDoubleSpinBox::up-arrow, QSpinBox::up-arrow {
    image: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-bottom: 4px solid #94A3B8;
}
QDoubleSpinBox::down-arrow, QSpinBox::down-arrow {
    image: none; width: 0; height: 0;
    border-left: 4px solid transparent; border-right: 4px solid transparent;
    border-top: 4px solid #94A3B8;
}
QPlainTextEdit#log {
    background: #0F172A; color: #94A3B8; border: 1px solid #0F172A;
    border-radius: 4px; padding: 10px;
    font-family: Consolas, "Courier New", monospace; font-size: 12px;
}

/* ---------------------------------------------------------------- таблицы */
QTableWidget, QTableView {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 6px;
    gridline-color: transparent; outline: 0;
    selection-background-color: transparent; selection-color: #1E293B;
    alternate-background-color: #FFFFFF;
}
QTableWidget::item, QTableView::item { border: none; padding: 0; }
QTableWidget::item:focus, QTableView::item:focus { outline: 0; }
QHeaderView { background: #F1F5F9; border: none; }
QHeaderView::section {
    background: #F1F5F9; color: #334155; font-size: 12px; font-weight: bold;
    border: none; border-bottom: 1px solid #CBD5E1;
    padding: 0 12px; height: 38px;
}
QHeaderView::section:hover { background: #E8EEF7; }
QTableCornerButton::section { background: #F1F5F9; border: none; }
QTableWidget QTableCornerButton::section { background: #F1F5F9; }

/* ------------------------------------------------------------- прокрутка */
QScrollBar:vertical {
    background: transparent; width: 10px; margin: 0; border: none;
}
QScrollBar::handle:vertical {
    background: #CBD5E1; border-radius: 5px; min-height: 28px;
}
QScrollBar::handle:vertical:hover { background: #94A3B8; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; border: none; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal {
    background: transparent; height: 10px; margin: 0; border: none;
}
QScrollBar::handle:horizontal {
    background: #CBD5E1; border-radius: 5px; min-width: 28px;
}
QScrollBar::handle:horizontal:hover { background: #94A3B8; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; border: none; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QScrollArea { background: transparent; border: none; }
QAbstractScrollArea::corner { background: transparent; border: none; }

/* ------------------------------------------------------- флажки и переключатели */
QCheckBox { color: #334155; font-size: 12.5px; spacing: 8px; }
QCheckBox::indicator {
    width: 15px; height: 15px; border-radius: 3px;
    border: 1px solid #94A3B8; background: #F8FAFC;
}
QCheckBox::indicator:checked { background: #2563EB; border: 1px solid #2563EB; }
QCheckBox::indicator:disabled { background: #E2E8F0; border-color: #CBD5E1; }

/* ------------------------------------------------------------ прогресс-бар */
QProgressBar {
    background: #E2E8F0; border: none; border-radius: 6px;
    height: 12px; text-align: center; color: transparent;
}
QProgressBar::chunk { background: #16A34A; border-radius: 6px; }

/* ----------------------------------------------------------- строка состояния */
QStatusBar {
    background: #E2E8F0; color: #334155; border: none;
    min-height: 30px; padding: 0 0 0 4px;
}
QStatusBar::item { border: none; }
QLabel#online-dot { color: #16A34A; font-size: 15px; font-weight: bold; }
QLabel#offline-dot { color: #DC2626; font-size: 15px; font-weight: bold; }
QLabel#online-text { color: #166534; font-weight: bold; font-size: 12px; }
QLabel#offline-text { color: #B91C1C; font-weight: bold; font-size: 12px; }
QLabel#status-text { color: #334155; font-size: 12px; }
QLabel#time-text { color: #475569; font-size: 12px; }

/* ------------------------------------------------------------ окно входа */
QWidget#login-header { background: #1E293B; border: none; }
QLabel#login-logo {
    background: #2563EB; color: #FFFFFF; font-size: 22px; font-weight: bold;
    border-radius: 8px;
}
QLabel#login-title { color: #FFFFFF; font-size: 20px; font-weight: bold; }
QLabel#login-subtitle { color: #94A3B8; font-size: 13px; }
QPushButton#login-settings {
    background: #334155; color: #94A3B8; border: 1px solid #475569;
    border-radius: 6px; font-size: 14px;
}
QPushButton#login-settings:hover { color: #FFFFFF; }
QLabel#login-error { color: #B91C1C; font-size: 12.5px; font-weight: bold; padding-left: 12px; }
QLabel#login-error[error="true"] {
    background: #FEF2F2; border: 1px solid #FCA5A5; border-radius: 5px;
}
QLabel#login-link { color: #2563EB; font-size: 12.5px; }
QLabel#demo-hint {
    color: #64748B; font-size: 11.5px; background: #F1F5F9;
    border: 1px solid #E2E8F0; border-radius: 5px;
}

/* --------------------------------------------------------------- диалоги */
QDialog#modal { background: #FFFFFF; }
QWidget#modal-header { background: #1E293B; border: none; }
QLabel#modal-title { color: #FFFFFF; font-size: 18px; font-weight: bold; }
QLabel#modal-logo {
    background: #2563EB; color: #FFFFFF; font-size: 16px; font-weight: bold;
    border-radius: 6px;
}
QMenu {
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 6px;
    padding: 4px;
}
QMenu::item { padding: 7px 24px 7px 12px; border-radius: 4px; color: #1E293B; }
QMenu::item:selected { background: #EFF6FF; color: #2563EB; }
QMenu::separator { height: 1px; background: #E2E8F0; margin: 4px 8px; }
QMessageBox { background: #FFFFFF; }
QMessageBox QLabel { font-size: 12.5px; }
QMessageBox QPushButton {
    background: #E2E8F0; color: #334155; border: none; border-radius: 4px;
    padding: 6px 16px; font-weight: bold; min-width: 70px;
}
QMessageBox QPushButton:hover { background: #CBD5E1; }
QMessageBox QPushButton:default { background: #2563EB; color: #FFFFFF; }
QMessageBox QPushButton:default:hover { background: #1D4ED8; }
"""

SECTIONS = [
    ("Управление объявлениями", ""),
    ("Справочники: Продавцы и Категории", ""),
    ("Справочники: Продавцы и Категории", ""),
    ("Продвижение объявления",
     "Выберите объявление и тариф — после оплаты формируется квитанция .pdf"),
    ("Журнал модерации",
     "История изменения статусов объявлений: кто, когда и по какой причине"),
    ("Формирование печатных форм и отчётов", ""),
    ("Импорт объявлений из файла Excel (.xlsx)", ""),
]

BUTTON_STYLES = {
    "danger": "btn-danger",
    "success": "btn-success",
    "purple": "btn-purple",
    "secondary": "btn-secondary",
    "dark": "btn-dark",
    "primary": "btn-primary",
}


def _button_role(text: str) -> str:
    text = text.lower()
    if any(word in text for word in ("удалить", "скрыть", "отклонить", "закрыть", "delete", "remove")):
        return "btn-danger"
    if any(word in text for word in ("добавить", "сохранить", "загрузить", "опубликовать", "применить", "проверить")):
        return "btn-success"
    if any(word in text for word in ("продви", "оплат", "квитанц")):
        return "btn-purple"
    if any(word in text for word in ("отмена", "сброс", "обновить", "экспорт", "обн.", "cancel", "reset")):
        return "btn-secondary"
    return "btn-primary"


def configure_application(app: QApplication | None = None) -> None:
    """Единая точка настройки темы: QSS + контрастный цвет плейсхолдеров."""
    app = app or QApplication.instance()
    if app is None:
        return
    app.setStyleSheet(APP_STYLE)
    palette = app.palette()
    # #94A3B8 на белом даёт контраст 2.56:1 — слишком слабо для подсказок.
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#64748B"))
    app.setPalette(palette)


def style_buttons(root: QWidget) -> None:
    """Назначает кнопкам объектные имена по их назначению (цвета из макетов)."""
    for button in root.findChildren(QPushButton):
        if button.objectName() and button.objectName() != "btn-auto":
            continue
        button.setObjectName(_button_role(button.text()))
    configure_application()
