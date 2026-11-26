"""Главное окно: шапка, боковое меню, рабочая область и строка состояния."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiClient
from .styles import SECTIONS, configure_application, style_buttons
from .theme import ROLE_LABELS, fmt_time
from .widgets.dictionaries_view import SellerView
from .widgets.import_view import ImportView
from .widgets.listings_view import ListingsView
from .widgets.moderation_view import ModerationView
from .widgets.promotion_view import PromotionView
from .widgets.reports_view import ReportsView

MENU_ITEMS = [
    ("Объявления", "📋"),
    ("Продавцы", "👥"),
    ("Категории", "📁"),
    ("Продвижение", "🚀"),
    ("Журнал модерации", "🛡"),
    ("Отчеты", "📊"),
    ("Импорт данных", "📥"),
]

MENU_HEIGHT = 45


class MainWindow(QMainWindow):
    def __init__(self, api: ApiClient):
        super().__init__()
        self.api = api
        self.setWindowTitle("Доска объявлений")
        self.resize(1100, 680)
        self.setMinimumSize(980, 600)

        central = QWidget()
        central.setObjectName("central")
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_header())

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        body.addWidget(self._build_menu())
        body.addWidget(self._build_workspace(), 1)
        root.addLayout(body, 1)
        self.setCentralWidget(central)

        self._build_status_bar()

        # Разделы: «Продавцы» и «Категории» показывают один экран справочников,
        # как в макете directories_form.svg (меню=7 пунктов, экран=1).
        self.listings = ListingsView(api, self.show_status, self)
        self.dictionaries = SellerView(api, self.show_status, self)
        self.sellers = self.dictionaries
        self.categories = self.dictionaries
        self.promotion = PromotionView(api, self.show_status, self)
        self.moderation = ModerationView(api, self.show_status, self)
        self.reports = ReportsView(api, self.show_status, self)
        self.imports = ImportView(api, self.show_status, self)
        for view in (self.listings, self.dictionaries, self.promotion,
                     self.moderation, self.reports, self.imports):
            self.pages.addWidget(view)
        # Пунктам меню соответствуют страницы; «Продавцы» и «Категории» — один экран.
        self.menu_pages = [
            self.listings, self.dictionaries, self.dictionaries, self.promotion,
            self.moderation, self.reports, self.imports,
        ]
        self._apply_menu_for_role()

        self.menu.currentRowChanged.connect(self._switch_section)
        self.menu.setCurrentRow(0)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check_server)
        self.timer.start(30000)

        self.refresh_user()

    # ------------------------------------------------------------------ шапка
    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("header")
        header.setFixedHeight(56)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(10)

        logo = QLabel("Д")
        logo.setObjectName("logo")
        logo.setFixedSize(28, 28)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title = QLabel("Доска объявлений")
        title.setObjectName("app-title")
        layout.addWidget(logo)
        layout.addWidget(title)
        layout.addStretch(1)

        user_box = QVBoxLayout()
        user_box.setSpacing(0)
        user_box.setContentsMargins(0, 0, 0, 0)
        self.user_name = QLabel("")
        self.user_name.setObjectName("user-name")
        self.user_name.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.user_role = QLabel("")
        self.user_role.setObjectName("user-role")
        self.user_role.setAlignment(Qt.AlignmentFlag.AlignRight)
        user_box.addWidget(self.user_name)
        user_box.addWidget(self.user_role)
        layout.addLayout(user_box)
        layout.addSpacing(4)

        self.logout_button = QPushButton("Выйти ➔")
        self.logout_button.setObjectName("logout")
        self.logout_button.setFixedSize(110, 28)
        self.logout_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logout_button.clicked.connect(self.logout)
        layout.addWidget(self.logout_button)
        return header

    # ---------------------------------------------------------------- меню
    def _build_menu(self) -> QWidget:
        holder = QWidget()
        holder.setObjectName("menu-holder")
        holder.setFixedWidth(210)
        holder.setStyleSheet("QWidget#menu-holder { background: #FFFFFF; border-right: 1px solid #E2E8F0; }")
        layout = QVBoxLayout(holder)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(0)
        self.menu = QListWidget()
        self.menu.setObjectName("menu")
        self.menu.setFrameShape(self.menu.Shape.NoFrame)
        self.menu.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for label, icon in MENU_ITEMS:
            item = QListWidgetItem()
            item.setSizeHint(QSize(210, MENU_HEIGHT))
            self.menu.addItem(item)
        layout.addWidget(self.menu)
        return holder

    def _apply_menu_for_role(self) -> None:
        """Подписи и доступность пунктов зависят от роли (как на рисунке 1)."""
        for index, (label, icon) in enumerate(MENU_ITEMS):
            self.menu.item(index).setText(f"{icon}   {label}")

    # ------------------------------------------------------------- рабочая область
    def _build_workspace(self) -> QWidget:
        workspace = QWidget()
        workspace.setObjectName("workspace")
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(25, 16, 25, 14)
        layout.setSpacing(0)

        self.section_title = QLabel()
        self.section_title.setObjectName("section-title")
        self.section_subtitle = QLabel()
        self.section_subtitle.setObjectName("section-subtitle")
        self.section_subtitle.setVisible(False)
        layout.addWidget(self.section_title)
        layout.addWidget(self.section_subtitle)
        layout.addSpacing(16)

        self.pages = QStackedWidget()
        layout.addWidget(self.pages, 1)
        return workspace

    def _build_status_bar(self) -> None:
        bar = QStatusBar()
        bar.setSizeGripEnabled(False)
        self.setStatusBar(bar)

        dot = QLabel("●")
        dot.setObjectName("online-dot")
        dot.setFixedWidth(14)
        dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.connection_label = QLabel("Сервер: Онлайн")
        self.connection_label.setObjectName("online-text")
        self.records_label = QLabel("")
        self.records_label.setObjectName("status-text")
        self.time_label = QLabel("")
        self.time_label.setObjectName("time-text")
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        bar.addWidget(dot)
        bar.setContentsMargins(20, 0, 20, 0)
        bar.addWidget(self.connection_label)
        bar.addWidget(self.records_label, 1)
        bar.addPermanentWidget(self.time_label)
        self._dot = dot

    # ----------------------------------------------------------------- события
    def _switch_section(self, index: int) -> None:
        if not 0 <= index < len(self.menu_pages):
            return
        view = self.menu_pages[index]
        self.pages.setCurrentWidget(view)
        title, subtitle = SECTIONS[index] if index < len(SECTIONS) else ("", "")
        self.section_title.setText(title)
        self.section_subtitle.setText(subtitle)
        self.section_subtitle.setVisible(bool(subtitle))
        if hasattr(view, "refresh"):
            view.refresh()

    def refresh_user(self) -> None:
        user = self.api.user or {}
        self.user_name.setText(user.get("login", ""))
        self.user_role.setText(f"Роль: {ROLE_LABELS.get(user.get('role'), user.get('role', ''))}")

    def show_status(self, message: str) -> None:
        # Каждый раздел сообщает свою сводку; время обновления — общее.
        self.records_label.setText(message)
        self.time_label.setText("Последнее обновление: " + datetime.now().strftime("%d.%m.%Y %H:%M:%S"))

    def check_server(self) -> None:
        online = self.api.health()
        self.connection_label.setText("Сервер: Онлайн" if online else "Сервер: недоступен")
        self.connection_label.setObjectName("online-text" if online else "offline-text")
        self._dot.setObjectName("online-dot" if online else "offline-dot")
        for widget in (self.connection_label, self._dot):
            widget.style().unpolish(widget)
            widget.style().polish(widget)

    def logout(self) -> None:
        self.api.logout()
        self.close()

    def closeEvent(self, event) -> None:  # noqa: N802
        self.timer.stop()
        super().closeEvent(event)


def run_client() -> None:
    """Создаёт приложение, показывает окно входа и затем главное окно."""
    import sys

    from PySide6.QtWidgets import QApplication

    from .login_window import LoginWindow
    from .styles import APP_STYLE

    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    configure_application(app)
    api = ApiClient()
    while True:
        login = LoginWindow(api)
        if not login.exec():
            return
        window = MainWindow(api)
        window.show()
        app.exec()
        if not api.logged_in:
            return


if __name__ == "__main__":
    run_client()
