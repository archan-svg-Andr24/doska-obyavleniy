"""Окно авторизации по макету `login_window.svg`."""
from __future__ import annotations

from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .api_client import ApiClient, ApiError
from .widgets.ui import transparent


class LoginWindow(QDialog):
    def __init__(self, api: ApiClient, parent=None):
        super().__init__(parent)
        self.api = api
        self.setWindowTitle("Вход в «Доску объявлений»")
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setFixedSize(560, 480)
        self.setStyleSheet(
            "QDialog { background: #FFFFFF; border: 2px solid #CBD5E1; border-radius: 10px; }"
        )

        settings = QSettings("AdsBoard", "Client")
        saved_login = settings.value("login", "admin")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Шапка
        header = QWidget()
        header.setObjectName("login-header")
        header.setFixedHeight(104)
        top = QHBoxLayout(header)
        top.setContentsMargins(28, 20, 28, 0)
        top.setSpacing(16)
        logo = QLabel("Д")
        logo.setObjectName("login-logo")
        logo.setFixedSize(42, 42)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = QLabel("Доска объявлений")
        title.setObjectName("login-title")
        subtitle = QLabel("Вход в систему")
        subtitle.setObjectName("login-subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        top.addWidget(logo)
        top.addLayout(titles)
        top.addStretch(1)
        self.settings_button = QPushButton("⚙")
        self.settings_button.setObjectName("login-settings")
        self.settings_button.setFixedSize(30, 30)
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.setToolTip("Адрес сервера")
        top.addWidget(self.settings_button)
        root.addWidget(header)

        body = QWidget()
        transparent(body)
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(32, 24, 32, 16)
        body_layout.setSpacing(0)
        root.addWidget(body)

        login_label = QLabel("Логин")
        login_label.setObjectName("form-label")
        body_layout.addWidget(login_label)
        body_layout.addSpacing(6)
        self.login = QLineEdit(saved_login)
        self.login.setFixedHeight(42)
        body_layout.addWidget(self.login)

        body_layout.addSpacing(20)
        password_label = QLabel("Пароль")
        password_label.setObjectName("form-label")
        body_layout.addWidget(password_label)
        body_layout.addSpacing(6)

        self.password = QLineEdit("admin123")
        self.password.setFixedHeight(42)
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        body_layout.addWidget(self.password)

        body_layout.addSpacing(12)
        self.message = QLabel("")
        self.message.setObjectName("login-error")
        self.message.setFixedHeight(32)
        self.message.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.message.setVisible(False)
        body_layout.addWidget(self.message)

        body_layout.addSpacing(10)
        extra = QHBoxLayout()
        self.remember = QCheckBox("Запомнить меня")
        self.remember.setChecked(bool(saved_login))
        forgot = QLabel('<a href="hint" style="color:#2563EB; text-decoration:none;">Забыли пароль?</a>')
        forgot.setObjectName("login-link")
        forgot.linkActivated.connect(
            lambda _: self._show_error(
                "Демо-доступ АРМ: admin / admin123, moderator / moder123. "
                "Пользовательские функции доступны на сайте."
            )
        )
        extra.addWidget(self.remember)
        extra.addStretch(1)
        extra.addWidget(forgot)
        body_layout.addLayout(extra)

        body_layout.addSpacing(14)
        self.enter = QPushButton("Войти  ➔")
        self.enter.setObjectName("btn-primary")
        self.enter.setFixedHeight(44)
        self.enter.setCursor(Qt.CursorShape.PointingHandCursor)
        body_layout.addWidget(self.enter)

        body_layout.addSpacing(10)
        demo = QLabel("АРМ администратора и модератора · пользователям — веб-версия")
        demo.setObjectName("demo-hint")
        demo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        demo.setFixedHeight(30)
        body_layout.addWidget(demo)

        self.settings_row = QWidget()
        settings_layout = QHBoxLayout(self.settings_row)
        settings_layout.setContentsMargins(0, 6, 0, 0)
        settings_layout.addWidget(QLabel("Адрес сервера:"))
        self.base_url = QLineEdit("http://127.0.0.1:8000")
        settings_layout.addWidget(self.base_url)
        self.settings_row.setVisible(False)
        body_layout.addWidget(self.settings_row)
        self.settings_button.clicked.connect(
            lambda: self.settings_row.setVisible(not self.settings_row.isVisible())
        )

        self.enter.clicked.connect(self.try_login)
        self.login.returnPressed.connect(self.try_login)
        self.password.returnPressed.connect(self.try_login)

    # ------------------------------------------------------------------- логика
    def _show_error(self, text: str) -> None:
        self.message.setText(text)
        self.message.setVisible(bool(text))
        self.message.setProperty("error", bool(text))
        self.message.style().unpolish(self.message)
        self.message.style().polish(self.message)

    def try_login(self) -> None:
        self.api.base_url = self.base_url.text().strip().rstrip("/")
        self.enter.setEnabled(False)
        self.enter.setText("Подключение…")
        try:
            self.api.login(self.login.text().strip(), self.password.text())
        except ApiError as exc:
            self._show_error(f"✖ {exc}")
            return
        finally:
            self.enter.setEnabled(True)
            self.enter.setText("Войти  ➔")
        role = (self.api.user or {}).get("role")
        if role not in ("admin", "moderator"):
            self.api.logout()
            self._show_error(
                "✖ Десктопное приложение предназначено для администратора и модератора. "
                "Пользуйтесь веб-версией сайта."
            )
            return
        if self.remember.isChecked():
            QSettings("AdsBoard", "Client").setValue("login", self.login.text().strip())
        self.accept()

    # Перетаскивание окна без системной рамки
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if hasattr(self, "_drag") and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag)
            event.accept()
