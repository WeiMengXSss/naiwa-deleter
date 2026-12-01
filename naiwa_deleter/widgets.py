"""奶蛙的气泡、询问卡片和按钮。

视觉参考 `repo/win-x64`：米白圆角卡片、深色文字、绿色主按钮。
询问卡片把问题、文件名和两个按钮放在同一个窗口里，避免当前这种
“气泡一个窗口、按钮另一个窗口”的割裂感。
"""
import sys

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygon
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

UI_FONT_FAMILIES = ["PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", "Noto Sans CJK SC", "Segoe UI", "sans-serif"]
CARD_BG = QColor(248, 247, 242, 252)
CARD_BORDER = QColor(231, 227, 216)
CARD_TEXT = QColor("#30322C")
CARD_SUB = QColor("#7D7F76")
ACCENT = "#2F5B3F"
ACCENT_DARK = "#24462F"
BUBBLE_BG = CARD_BG
BUBBLE_FG = CARD_TEXT

_POPUP_FLAGS = (
    Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.Tool
    | Qt.WindowType.WindowStaysOnTopHint
)


def _popup(widget):
    widget.setWindowFlags(_POPUP_FLAGS)
    if sys.platform == "darwin":
        widget.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    widget.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _font(size=13, weight=QFont.Weight.Normal):
    return QFont(UI_FONT_FAMILIES, size, weight)


def _screen_geo():
    from PyQt6.QtGui import QGuiApplication

    screen = QGuiApplication.primaryScreen()
    return screen.availableGeometry() if screen else None


class Bubble(QWidget):
    """单行/双行状态气泡，用于删除失败、超时等提示。"""

    TAIL_H = 9
    PADDING_X = 14
    PADDING_Y = 9

    def __init__(self, text=""):
        super().__init__()
        _popup(self)
        self.setFont(_font(12, QFont.Weight.DemiBold))
        self.setText(text)

    def setText(self, text):
        self._text = text
        fm = QFontMetrics(self.font())
        w = min(360, fm.horizontalAdvance(text) + self.PADDING_X * 2)
        h = fm.height() + self.PADDING_Y * 2
        self.setFixedSize(w, h + self.TAIL_H)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        card_rect = self.rect().adjusted(1, 1, -1, -self.TAIL_H)
        p.setPen(QPen(CARD_BORDER, 1))
        p.setBrush(BUBBLE_BG)
        p.drawRoundedRect(card_rect, 18, 18)
        mid = card_rect.bottom()
        cx = self.width() / 2
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(BUBBLE_BG)
        p.drawPolygon(QPolygon([
            QPoint(int(cx - 7), int(mid - 1)),
            QPoint(int(cx), int(self.height() - 1)),
            QPoint(int(cx + 7), int(mid - 1)),
        ]))
        p.setPen(QPen(BUBBLE_FG))
        p.setFont(self.font())
        p.drawText(
            card_rect.adjusted(self.PADDING_X, 0, -self.PADDING_X, 0),
            Qt.AlignmentFlag.AlignCenter,
            self._text,
        )
        p.end()

    def show_above(self, pet_center_x, pet_top, geo=None):
        if geo is None:
            geo = _screen_geo()
        x = int(pet_center_x - self.width() / 2)
        y = int(pet_top - self.height() + 6)
        if geo is not None:
            x = _clamp(x, geo.left() + 8, geo.right() - self.width() - 8)
            y = _clamp(y, geo.top() + 8, geo.bottom() - self.height() - 8)
        self.move(x, y)
        self.show()


class AskCard(QWidget):
    """参考版的一体化询问卡：问题、文件名、是和不是。"""

    accepted = pyqtSignal()
    declined = pyqtSignal()

    def __init__(self, question="是它吗？", filename=""):
        super().__init__()
        _popup(self)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._side = 1
        self._question = question
        self._filename = filename

        self.setFixedWidth(378)
        self.setMinimumHeight(150)
        self.setFont(_font(13))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(7)

        self.question_label = QLabel(question)
        self.question_label.setFont(_font(17, QFont.Weight.Bold))
        self.question_label.setStyleSheet(f"color: {CARD_TEXT.name()}; background: transparent;")
        layout.addWidget(self.question_label)

        self.file_label = QLabel(filename)
        self.file_label.setFont(_font(11))
        self.file_label.setStyleSheet(f"color: {CARD_SUB.name()}; background: transparent;")
        fm = QFontMetrics(self.file_label.font())
        self.file_label.setText(fm.elidedText(filename, Qt.TextElideMode.ElideMiddle, 330))
        self.file_label.setMaximumWidth(330)
        layout.addWidget(self.file_label)
        layout.addSpacing(4)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.btn_yes = QPushButton("是的就是它")
        self.btn_no = QPushButton("不对，搞错了")
        for b in (self.btn_yes, self.btn_no):
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFixedHeight(34)
            b.setFont(_font(12, QFont.Weight.DemiBold))
            row.addWidget(b)
        row.setStretch(0, 3)
        row.setStretch(1, 2)
        self.btn_yes.setStyleSheet(
            f"""
            QPushButton {{
                background: {ACCENT}; color: white; border: 1px solid {ACCENT};
                border-radius: 17px; padding: 0 12px;
            }}
            QPushButton:hover {{ background: {ACCENT_DARK}; border-color: {ACCENT_DARK}; }}
            QPushButton:pressed {{ background: #1E3B27; }}
            """
        )
        self.btn_no.setStyleSheet(
            """
            QPushButton {
                background: #FDFCF8; color: #62645C;
                border: 1px solid #D8D2C3; border-radius: 17px; padding: 0 12px;
            }
            QPushButton:hover { background: #F4F1E8; }
            QPushButton:pressed { background: #EAE6DB; }
            """
        )
        layout.addLayout(row)

        self.btn_yes.clicked.connect(self.accepted)
        self.btn_no.clicked.connect(self.declined)
        self.adjustSize()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -1, -1)
        p.setPen(QPen(CARD_BORDER, 1))
        p.setBrush(CARD_BG)
        p.drawRoundedRect(rect, 18, 18)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(CARD_BG)
        mid = self.height() / 2
        if self._side > 0:
            tri = QPolygon([QPoint(1, int(mid - 7)), QPoint(-8, int(mid)), QPoint(1, int(mid + 7))])
        else:
            tri = QPolygon([QPoint(self.width() - 1, int(mid - 7)),
                            QPoint(self.width() + 8, int(mid)),
                            QPoint(self.width() - 1, int(mid + 7))])
        p.drawPolygon(tri)
        p.end()

    def show_beside(self, pet_rect, geo=None, target_pos=None):
        """优先放在奶蛙空的一侧；如果会盖住文件，就换到另一侧。"""
        if geo is None:
            geo = _screen_geo()
        self.adjustSize()
        w, h = self.width(), self.height()
        right_x = pet_rect.right() + 16
        left_x = pet_rect.left() - 16 - w
        right_ok = right_x + w <= geo.right() - 8
        left_ok = left_x >= geo.left() + 8

        prefer_right = True
        if target_pos is not None and target_pos.x() > pet_rect.center().x():
            prefer_right = False
        if prefer_right and not right_ok:
            prefer_right = False
        if not prefer_right and not left_ok:
            prefer_right = right_ok

        self._side = 1 if prefer_right else -1
        x = right_x if prefer_right else left_x
        y = _clamp(pet_rect.top() + 6, geo.top() + 10, geo.bottom() - h - 10)
        x = _clamp(x, geo.left() + 8, geo.right() - w - 8)
        self.move(x, y)
        self.show()
        self.raise_()
        self.update()
