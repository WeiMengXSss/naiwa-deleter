"""奶蛙头顶的气泡和「是 / 不是」按钮。样式参考 naiwa-pet：深色圆角、白字、小尾巴。"""
import sys

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import (QGraphicsDropShadowEffect, QHBoxLayout, QPushButton, QWidget)

UI_FONT_FAMILIES = ["PingFang SC", "Microsoft YaHei", "Hiragino Sans GB", "Noto Sans CJK SC", "Segoe UI", "sans-serif"]
BUBBLE_BG = QColor(28, 30, 36, 235)
BUBBLE_FG = QColor("#FFFFFF")
ACCENT = "#FFD54A"   # 奶蛙黄
ACCENT_DARK = "#3a2e00"

_WINDOW_FLAGS = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)


def _popup_flags(widget):
    widget.setWindowFlags(_WINDOW_FLAGS)
    if sys.platform == "darwin":
        widget.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
    widget.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    widget.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)


def _tail_path(width, height, tail_h, tail_w):
    """圆角矩形 + 底部中间的小三角尾巴。"""
    path = QPainterPath()
    path.addRoundedRect(0.0, 0.0, float(width), float(height - tail_h), 14.0, 14.0)
    cx = width / 2
    tail = QPainterPath()
    tail.moveTo(cx - tail_w, float(height - tail_h) - 1)
    tail.lineTo(cx, float(height))
    tail.lineTo(cx + tail_w, float(height - tail_h) - 1)
    tail.closeSubpath()
    return path.united(tail)


class Bubble(QWidget):
    TAIL_H = 9
    PADDING_X = 12
    PADDING_Y = 6

    def __init__(self, text=""):
        super().__init__()
        _popup_flags(self)
        self.setFont(QFont(UI_FONT_FAMILIES, 12, QFont.Weight.DemiBold))
        self.setText(text)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(14)
        shadow.setOffset(0, 3)
        shadow.setColor(QColor(0, 0, 0, 70))
        self.setGraphicsEffect(shadow)

    def setText(self, text):
        self._text = text
        fm = QFontMetrics(self.font())
        w = fm.horizontalAdvance(text) + self.PADDING_X * 2
        h = fm.height() + self.PADDING_Y * 2
        self.setFixedSize(w, h + self.TAIL_H)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(BUBBLE_BG)
        p.drawPath(_tail_path(self.width(), self.height(), self.TAIL_H, 7))
        p.setPen(QPen(BUBBLE_FG))
        p.setFont(self.font())
        p.drawText(self.rect().adjusted(self.PADDING_X, 0, -self.PADDING_X, -self.TAIL_H),
                   Qt.AlignmentFlag.AlignCenter, self._text)
        p.end()

    def show_above(self, pet_global_x_center, pet_global_top, geo=None):
        if geo is None:
            geo = _screen_geo()
        x = int(pet_global_x_center - self.width() / 2)
        y = int(pet_global_top - self.height() + 6)
        if geo is not None:
            x = max(geo.left() + 8, min(x, geo.right() - self.width() - 8))
            y = max(geo.top() + 8, y)
        self.move(x, y)
        self.show()
        _slide_in(self, dx=0, dy=-12)


def _screen_geo():
    from PyQt6.QtGui import QGuiApplication
    screen = QGuiApplication.screenAt(QGuiApplication.primaryScreen().geometry().center())
    return screen.geometry() if screen else None


def _slide_in(widget, dx=0, dy=0):
    from PyQt6.QtCore import QEasingCurve, QPoint, QPropertyAnimation
    target = widget.pos()
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(160)
    anim.setStartValue(target + QPoint(dx, dy))
    anim.setEndValue(target)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


class Choices(QWidget):
    """「是 / 不是」两个按钮。"""

    accepted = pyqtSignal()
    declined = pyqtSignal()

    def __init__(self, yes_text="是", no_text="不是"):
        super().__init__()
        _popup_flags(self)
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        base = """
            QPushButton {{
                border-radius: 15px; padding: 7px 16px; min-width: 38px;
                font-family: {font}; font-size: 12px; font-weight: 600;
            }}
        """.format(font=", ".join(f"'{f}'" for f in UI_FONT_FAMILIES))

        self.btn_yes = QPushButton(yes_text)
        self.btn_yes.setStyleSheet(base + f"""
            QPushButton {{ background-color: {ACCENT}; color: {ACCENT_DARK}; border: 1px solid {ACCENT}; }}
            QPushButton:hover {{ background-color: #FFE27A; }}
            QPushButton:pressed {{ background-color: #F0C23A; }}
        """)
        self.btn_no = QPushButton(no_text)
        self.btn_no.setStyleSheet(base + """
            QPushButton { background-color: rgba(28,30,36,235); color: white; border: 1px solid rgba(255,255,255,60); }
            QPushButton:hover { background-color: rgba(60,64,76,245); }
            QPushButton:pressed { background-color: rgba(20,22,26,245); }
        """)
        for b in (self.btn_yes, self.btn_no):
            shadow = QGraphicsDropShadowEffect(b)
            shadow.setBlurRadius(10)
            shadow.setOffset(0, 3)
            shadow.setColor(QColor(0, 0, 0, 60))
            b.setGraphicsEffect(shadow)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            layout.addWidget(b)
        self.btn_yes.clicked.connect(self.accepted)
        self.btn_no.clicked.connect(self.declined)
        self.setLayout(layout)

    def show_below(self, pet_global_x_center, pet_global_bottom, geo=None):
        self.layout().activate()
        self.adjustSize()
        if geo is None:
            geo = _screen_geo()
        x = int(pet_global_x_center - self.width() / 2)
        y = int(pet_global_bottom + 10)
        if geo is not None:
            if y + self.height() > geo.bottom() - 8:
                y = int(pet_global_bottom - self.height() * 0.55)
            x = max(geo.left() + 8, min(x, geo.right() - self.width() - 8))
            y = max(geo.top() + 8, min(y, geo.bottom() - self.height() - 8))
        self.move(x, y)
        self.show()
        _slide_in(self, dx=0, dy=12)
