"""Переиспользуемые элементы интерфейса: карточки, бейджи, таблицы, шапки окон.

Все размеры и цвета взяты из макетов, поэтому экраны приложения выглядят
так же, как рисунки в разделе 2 отчёта.
"""
from __future__ import annotations

from typing import Any, Sequence

from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..styles import APP_STYLE  # noqa: F401  (единая точка импорта темы)
from ..theme import PALETTE

PILL_ROLE = Qt.ItemDataRole.UserRole + 7
PILL_COLORS_ROLE = Qt.ItemDataRole.UserRole + 8
ALIGN_ROLE = Qt.ItemDataRole.UserRole + 9
MUTED_ROLE = Qt.ItemDataRole.UserRole + 10
BOLD_ROLE = Qt.ItemDataRole.UserRole + 11
TWO_LINE_ROLE = Qt.ItemDataRole.UserRole + 12
ROW_TINT_ROLE = Qt.ItemDataRole.UserRole + 13


# --------------------------------------------------------------------- разметка
def card(*, soft: bool = False, strong: bool = False, accent: str | None = None) -> tuple[QFrame, QVBoxLayout]:
    """Белая карточка со скруглением 6 px и необязательной цветной полосой сверху."""
    frame = QFrame()
    frame.setObjectName("card-strong" if strong else "card-soft" if soft else "card")
    outer = QVBoxLayout(frame)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.setSpacing(0)
    if accent:
        bar = QFrame()
        bar.setObjectName("accent")
        bar.setFixedHeight(5)
        bar.setStyleSheet(f"background: {accent}; border: none; border-radius: 0;")
        outer.addWidget(bar)
    body = QWidget()
    body.setObjectName("card-body")
    body.setStyleSheet("QWidget#card-body { background: transparent; border: none; }")
    layout = QVBoxLayout(body)
    layout.setContentsMargins(16, 14, 16, 16)
    layout.setSpacing(10)
    outer.addWidget(body)
    frame.body = layout  # type: ignore[attr-defined]
    return frame, layout


def panel(color: str, css_name: str = "", *, padding: int = 12) -> tuple[QFrame, QVBoxLayout]:
    """Цветная врезка-панель внутри карточки."""
    frame = QFrame()
    frame.setObjectName(css_name or "card-soft")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(4)
    return frame, layout


def transparent(widget: QWidget) -> QWidget:
    """Прозрачный контейнер без рамки.

    Важно: стиль задаётся по objectName, иначе `background: transparent`
    каскадно применяется к дочерним кнопкам и стирает их цвета.
    """
    name = widget.objectName() or "transparent-holder"
    widget.setObjectName(name)
    widget.setStyleSheet(f"QWidget#{name} {{ background: transparent; border: none; }}")
    return widget


def divider(vertical: bool = False) -> QFrame:
    line = QFrame()
    line.setObjectName("divider")
    if vertical:
        line.setFixedWidth(1)
    else:
        line.setFixedHeight(1)
    return line


def title(text: str, *, size: int | None = None, color: str | None = None,
          object_name: str = "card-title", bold: bool = True) -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    if size or color or not bold:
        styles = [f"font-size: {size}px" if size else "",
                  f"color: {color}" if color else "",
                  "font-weight: normal" if not bold else ""]
        label.setStyleSheet("; ".join(part for part in styles if part) + ";")
    return label


def caption(text: str, *, color: str | None = None, size: float | None = None) -> QLabel:
    label = QLabel(text)
    label.setObjectName("field-label")
    if color or size:
        styles = [f"color: {color}" if color else "", f"font-size: {size}px" if size else ""]
        label.setStyleSheet("; ".join(part for part in styles if part) + ";")
    return label


def hint(text: str, *, amber: bool = False, green: bool = False) -> QLabel:
    label = QLabel(text)
    label.setObjectName("hint-amber" if amber else "hint-green" if green else "hint")
    label.setWordWrap(True)
    return label


def field(label: str, widget: QWidget, *, required: bool = False) -> QWidget:
    """Подпись над полем — как в формах макетов."""
    holder = QWidget()
    transparent(holder)
    box = QVBoxLayout(holder)
    box.setContentsMargins(0, 0, 0, 0)
    box.setSpacing(5)
    text = QLabel(f"{label} <span style='color:#DC2626'>*</span>" if required else label)
    text.setObjectName("form-label")
    text.setTextFormat(Qt.TextFormat.RichText)
    box.addWidget(text)
    box.addWidget(widget)
    return holder


def form_row(*widgets: QWidget, spacing: int = 12) -> QHBoxLayout:
    row = QHBoxLayout()
    row.setSpacing(spacing)
    for widget in widgets:
        row.addWidget(widget, 1)
    return row


def stretch_row() -> QHBoxLayout:
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(8)
    return row


class Pill(QLabel):
    """Бейдж-«пилюля»: цветной фон, скругление по высоте, жирный мелкий текст."""

    def __init__(self, text: str = "", bg: str = PALETTE["surface_soft"],
                 fg: str = PALETTE["text_soft"], *, padding: int = 10, parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.set_colors(bg, fg, padding)

    def set_colors(self, bg: str, fg: str, padding: int = 10) -> None:
        self.setStyleSheet(
            f"background: {bg}; color: {fg}; border: none; border-radius: 10px;"
            f"padding: 2px {padding}px; font-size: 11px; font-weight: bold;"
        )

    def set_badge(self, bg: str, fg: str, text: str | None = None) -> None:
        if text is not None:
            self.setText(text)
        self.set_colors(bg, fg)


def avatar(text: str, *, size: int = 40, bg: str = PALETTE["teal"], fg: str = "#FFFFFF") -> QLabel:
    label = QLabel(text)
    label.setFixedSize(size, size)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setStyleSheet(
        f"background: {bg}; color: {fg}; border-radius: {size // 2}px;"
        f"font-size: {max(11, size // 3)}px; font-weight: bold;"
    )
    return label


# ---------------------------------------------------------------------- таблица
class TableDelegate(QStyledItemDelegate):
    """Рисует строки как в макетах: без сетки, линия снизу, «пилюли» для статусов."""

    def __init__(self, parent=None, *, row_height: int = 44, padding: int = 10):
        super().__init__(parent)
        self.row_height = row_height
        self.padding = padding

    def sizeHint(self, option: QStyleOptionViewItem, index) -> QSize:
        base = super().sizeHint(option, index)
        height = self.row_height
        if index.data(TWO_LINE_ROLE):
            height = max(height, 56)
        return QSize(base.width(), height)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.save()
        try:
            self._paint(painter, option, index)
        finally:
            painter.restore()

    def _paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = option.rect

        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if selected:
            background = QColor("#EFF6FF")
        else:
            tint = index.data(ROW_TINT_ROLE)
            background = QColor(tint) if tint else QColor(option.palette.base().color())
        painter.fillRect(rect, background)

        pen = QPen(QColor(PALETTE["line"]))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())

        pill = index.data(PILL_ROLE)
        colors = index.data(PILL_COLORS_ROLE)
        if pill and colors:
            self._paint_pill(painter, rect, str(pill), tuple(colors), index)
            return

        text = index.data(Qt.ItemDataRole.DisplayRole)
        if text in (None, ""):
            return

        font = QFont(option.font)
        if index.data(BOLD_ROLE):
            font.setBold(True)
        two_line = index.data(TWO_LINE_ROLE)
        if two_line:
            self._paint_two_lines(painter, rect, font, str(text), str(two_line), index)
            return

        color = QColor(PALETTE["ink"] if selected or index.data(BOLD_ROLE) else
                       PALETTE["text_soft"] if index.data(MUTED_ROLE) else PALETTE["text"])
        painter.setFont(font)
        painter.setPen(QPen(color))
        align = index.data(ALIGN_ROLE) or int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        area = rect.adjusted(self.padding, 0, -self.padding, 0)
        text = QFontMetrics(font).elidedText(str(text), Qt.TextElideMode.ElideRight, area.width())
        painter.drawText(area, int(align), text)

    def _paint_pill(self, painter: QPainter, rect: QRect, text: str, colors: tuple, index) -> None:
        bg, fg = colors[0], colors[1]
        font = QFont(painter.font())
        font.setPointSizeF(max(7.5, font.pointSizeF() - 1.0))
        font.setBold(True)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        avail = rect.width() - 2 * self.padding
        width = min(metrics.horizontalAdvance(text) + 24, avail)
        height = 22
        area = rect.adjusted(self.padding, 0, -self.padding, 0)
        align = index.data(ALIGN_ROLE) or int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        if align & int(Qt.AlignmentFlag.AlignRight):
            left = area.right() - width
        elif align & int(Qt.AlignmentFlag.AlignHCenter):
            left = area.center().x() - width // 2
        else:
            left = area.left()
        pill_rect = QRect(left, rect.center().y() - height // 2, width, height)
        path = QPainterPath()
        path.addRoundedRect(pill_rect, height / 2, height / 2)
        painter.fillPath(path, QColor(bg))
        painter.setPen(QPen(QColor(fg)))
        painter.drawText(
            pill_rect.adjusted(6, 0, -6, 0),
            int(Qt.AlignmentFlag.AlignCenter),
            metrics.elidedText(text, Qt.TextElideMode.ElideRight, width - 14),
        )

    def _paint_two_lines(self, painter, rect, font, first, second, index) -> None:
        painter.setFont(font)
        metrics = QFontMetrics(font)
        area = rect.adjusted(self.padding, 0, -self.padding, 0)
        top = area.top() + area.height() // 2 - metrics.height() + 5
        first_rect = QRect(area.left(), top, area.width(), metrics.height())
        small = QFont(font)
        small.setPointSizeF(max(7.5, font.pointSizeF() - 1))
        small_metrics = QFontMetrics(small)
        second_rect = QRect(area.left(), top + metrics.height() + 1, area.width(), small_metrics.height())
        painter.setPen(QPen(QColor(PALETTE["text"])))
        painter.drawText(first_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         metrics.elidedText(first, Qt.TextElideMode.ElideRight, area.width()))
        painter.setFont(small)
        painter.setPen(QPen(QColor(PALETTE["faint"])))
        painter.drawText(second_rect, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                         small_metrics.elidedText(second, Qt.TextElideMode.ElideRight, area.width()))


class DataTable(QTableWidget):
    """Таблица пластин макетов: только горизонтальные линии, высота строки 44 px."""

    def __init__(self, headers: Sequence[str], *, row_height: int = 44, parent=None):
        super().__init__(0, len(headers), parent)
        self.setHorizontalHeaderLabels(list(headers))
        self._row_height = row_height
        self._delegate = TableDelegate(self, row_height=row_height)
        self.setItemDelegate(self._delegate)
        self.setShowGrid(False)
        self.setAlternatingRowColors(False)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setWordWrap(False)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(row_height)
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setMinimumSectionSize(40)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        header.setFixedHeight(38)
        self.viewport().setAutoFillBackground(False)
        self.setStyleSheet("QTableWidget { border: none; background: #FFFFFF; }")
        # Горизонтальная прокрутка не нужна: последняя колонка растягивается.
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def set_columns(self, widths: Sequence[int | None]) -> None:
        """Явные ширины в пикселях; None — тянется, "auto" — по содержимому."""
        header = self.horizontalHeader()
        header.setStretchLastSection(False)
        for index, width in enumerate(widths):
            if width is None:
                header.setSectionResizeMode(index, QHeaderView.ResizeMode.Stretch)
            elif width == "auto":
                header.setSectionResizeMode(index, QHeaderView.ResizeMode.ResizeToContents)
            else:
                header.setSectionResizeMode(index, QHeaderView.ResizeMode.Fixed)
                self.setColumnWidth(index, width)


def cell(table: DataTable, row: int, column: int, *, text: str = "", payload: dict | None = None,
         pill: str | None = None, colors: tuple[str, str] | None = None,
         align: int | None = None, muted: bool = False, bold: bool = False,
         two_line: str | None = None, tint: str | None = None) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    # Полное значение доступно по наведению: в узких колонках delegate
    # эллипсирует текст, но информация не должна теряться.
    tooltip = text or (str(pill) if pill else "")
    if two_line:
        tooltip = "\n".join(part for part in (tooltip, str(two_line)) if part)
    if tooltip:
        item.setToolTip(tooltip)
    item.setData(Qt.ItemDataRole.UserRole, payload)
    if pill is not None:
        item.setData(PILL_ROLE, pill)
        item.setData(PILL_COLORS_ROLE, colors or (PALETTE["surface_soft"], PALETTE["text_soft"]))
    if align is not None:
        item.setData(ALIGN_ROLE, int(align))
    if muted:
        item.setData(MUTED_ROLE, True)
    if bold:
        item.setData(BOLD_ROLE, True)
    if two_line:
        item.setData(TWO_LINE_ROLE, two_line)
    if tint:
        item.setData(ROW_TINT_ROLE, tint)
    table.setItem(row, column, item)
    return item


class EmptyState(QWidget):
    """Заглушка для пустой таблицы — вместо чистого белого поля."""

    def __init__(self, text: str = "Нет данных", hint_text: str | None = None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(6)
        icon = QLabel("◌")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(f"color: {PALETTE['faint']}; font-size: 30px;")
        message = QLabel(text)
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message.setStyleSheet(f"color: {PALETTE['text_soft']}; font-size: 13px; font-weight: bold;")
        layout.addWidget(icon)
        layout.addWidget(message)
        if hint_text:
            sub = QLabel(hint_text)
            sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sub.setStyleSheet(f"color: {PALETTE['faint']}; font-size: 11.5px;")
            layout.addWidget(sub)


def table_with_empty_state(table: DataTable, text: str, hint_text: str | None = None) -> EmptyState:
    """Показывает заглушку поверх таблицы, когда строк нет."""
    state = EmptyState(text, hint_text, table.viewport())
    state.hide()

    def toggle(*_args) -> None:
        try:
            empty = table.rowCount() == 0
        except RuntimeError:  # таблица уже уничтожена вместе с окном
            return
        state.setGeometry(table.viewport().rect())
        state.setVisible(empty)

    table.model().rowsInserted.connect(toggle)
    table.model().rowsRemoved.connect(toggle)
    table.model().modelReset.connect(toggle)
    table.model().layoutChanged.connect(toggle)
    table.resizeEvent = _wrap_resize(table, state)  # type: ignore[assignment]
    toggle()
    return state


def _wrap_resize(table: QTableWidget, state: QWidget):
    base = QTableWidget.resizeEvent

    def resize(event, _table=table, _state=state, _base=base):
        _base(_table, event)
        _state.setGeometry(_table.viewport().rect())

    return resize


# ------------------------------------------------------------------- шапка окон
class ModalHeader(QWidget):
    """Тёмная шапка модального окна: логотип, заголовок, кнопка закрытия."""

    def __init__(self, text: str, parent=None, *, height: int = 56):
        super().__init__(parent)
        self.setObjectName("modal-header")
        self.setFixedHeight(height)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "QWidget#modal-header { background: #1E293B; border: none;"
            " border-top-left-radius: 6px; border-top-right-radius: 6px; }"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 0, 20, 0)
        layout.setSpacing(12)
        logo = QLabel("Д")
        logo.setObjectName("modal-logo")
        logo.setFixedSize(28, 28)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title = QLabel(text)
        self.title.setObjectName("modal-title")
        self.close_button = QPushButton("✕")
        self.close_button.setObjectName("dialog-close")
        self.close_button.setFixedSize(34, 28)
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(logo)
        layout.addWidget(self.title)
        layout.addStretch(1)
        layout.addWidget(self.close_button)


class Toolbar(QWidget):
    """Ряд кнопок-действий; опционально с растяжкой и подписью слева."""

    def __init__(self, parent=None, *, spacing: int = 8):
        super().__init__(parent)
        transparent(self)
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(spacing)


def button(text: str, role: str = "primary", *, width: int | None = None,
           height: int = 34, icon: str | None = None) -> QPushButton:
    widget = QPushButton(f"{icon} {text}" if icon else text)
    widget.setObjectName(f"btn-{role}")
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setFixedHeight(height)
    if width:
        widget.setFixedWidth(width)
    return widget


def link_button(text: str) -> QPushButton:
    widget = QPushButton(text)
    widget.setObjectName("btn-link")
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setFixedHeight(24)
    return widget


def apply_theme(widget: QWidget) -> None:
    widget.setStyleSheet(APP_STYLE)


def set_layout_margins(layout: QLayout, left: int, top: int, right: int, bottom: int) -> None:
    layout.setContentsMargins(left, top, right, bottom)
