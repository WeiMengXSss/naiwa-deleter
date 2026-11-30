"""一次「奶蛙吃文件」表演。

右键文件 → 常驻托盘接到请求 → 奶蛙从离文件近的那一侧屏幕边跑进来 →
在旁边停下大笑 1~3 秒 → 抬手指向文件、歪头问「是它吗？」→ 用户点「是 / 不是」→
「是」：再大笑几秒 → 张嘴把文件吸进嘴里（进回收站）→ 跑出屏幕 → 本窗口关闭。
「不是」：说一句「那算了」→ 跑走。

本文件只负责一次表演窗口；常驻托盘与单实例转发在 resident.py，
表演结束发 done 让窗口销毁，不会退出常驻进程。
坐标约定：主窗口铺满目标所在的那块屏幕（完全透明、不挡鼠标、不抢焦点），
主窗口里的局部坐标 == 屏幕坐标减去 screen.geometry().topLeft()。
"""
import math
import os
import random
import sys
import time

from PyQt6.QtCore import (QEasingCurve, QFileInfo, QPoint, QPointF, QPropertyAnimation, QRect, QSize, QTimer,
                          Qt, pyqtProperty, pyqtSignal)
from PyQt6.QtGui import (QColor, QCursor, QFont, QFontMetrics, QGuiApplication, QPainter, QPainterPath, QPen)
from PyQt6.QtWidgets import (QFileIconProvider, QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QLabel, QStyle, QWidget)

from .audio import Audio
from .clips import ClipBank, ClipView
from .resources import log
from .widgets import UI_FONT_FAMILIES, Bubble, Choices

WALK_SPEED = 300        # 逻辑像素 / 秒
PET_SCALE = 0.243       # 和 naiwa-pet 默认「中」号对齐：640x618 画布上人物约 150px 高
STAND_GAP_EXTRA = 18    # 奶蛙身体和文件图标之间留的空隙
FEET_DROP = 46          # 脚底落在文件图标中心下面多少
ICON_SIZE = 48          # 吃掉时显示的临时文件图标边长
CONFIRM_TIMEOUT_MS = 25000
MOUTH_Y = 121           # drag 张嘴帧里嘴巴中心的 y（640x618 画布坐标）
CHEW_MS = 500           # 咀嚼动画时长（6 帧 @12fps）

ASK_TEXTS = ("是它吗？",)
BYE_TEXTS = ("那算了～", "好吧，留着它", "不是就算啦")
FULL_TEXTS = ("嗝～", "好吃", "饱了")
FAIL_TEXTS = ("呃，没吃动…", "咬到舌头了…")


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class NaiwaDeleter(QWidget):
    done = pyqtSignal()
    phaseChanged = pyqtSignal(str)

    def __init__(self, target_file=None, target_pos=None, demo=False, seed=None):
        super().__init__()
        self.target_file = target_file
        self.demo = demo
        self.phase = "idle"
        self.rng = random.Random(seed)
        self._next_fn = None
        self._bob = 0
        self._feet_x = 0.0
        self._feet_y = 0.0
        self._ring_visible = False
        self._ring_center = QPoint()
        self._ring_t0 = time.monotonic()

        screen = QGuiApplication.screenAt(target_pos or QCursor.pos()) or QGuiApplication.primaryScreen()
        self.screen_geo = screen.geometry()
        self.dpr = screen.devicePixelRatio()
        self.target_pos = QPoint(target_pos) if target_pos is not None else self.screen_geo.center()
        self.target_local = self.target_pos - self.screen_geo.topLeft()

        flags = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool
                 | Qt.WindowType.WindowDoesNotAcceptFocus)
        transparent_input = getattr(Qt.WindowType, "WindowTransparentForInput", None)
        if transparent_input is not None:
            flags |= transparent_input
        self.setWindowFlags(flags)
        if sys.platform == "darwin":
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setGeometry(self.screen_geo)

        self.bank = ClipBank(scale=PET_SCALE, dpr=self.dpr)
        self.scale = self.bank.scale
        self.body_w = round(320 * self.scale)
        self.gap = round(self.body_w / 2 + ICON_SIZE / 2 + STAND_GAP_EXTRA)

        self.pet = ClipView(self.bank, self)
        self.pet.hide()

        self.file_icon = QLabel(self)
        self.file_icon.setFixedSize(ICON_SIZE, ICON_SIZE)
        self.file_icon.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        icon_shadow = QGraphicsDropShadowEffect(self.file_icon)
        icon_shadow.setBlurRadius(18)
        icon_shadow.setOffset(0, 0)
        icon_shadow.setColor(QColor(0, 0, 0, 190))
        self.file_icon.setGraphicsEffect(icon_shadow)
        self.file_icon.hide()
        self._load_file_icon()

        self.bubble = Bubble("是它吗？")
        self.choices = Choices("是", "不是")
        self.choices.accepted.connect(self.accept)
        self.choices.declined.connect(self.decline)

        self.audio = Audio()

        self._step_timer = QTimer(self)
        self._step_timer.setSingleShot(True)
        self._step_timer.timeout.connect(self._run_next)

        self._confirm_timer = QTimer(self)
        self._confirm_timer.setSingleShot(True)
        self._confirm_timer.timeout.connect(lambda: self.decline(quiet=True))

        self._ring_timer = QTimer(self)
        self._ring_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._ring_timer.setInterval(33)
        self._ring_timer.timeout.connect(self.update)

        self._anims = []

    def _enter(self, name):
        self.phase = name
        self.phaseChanged.emit(name)

    # ---------- 对外 ----------

    def start(self):
        self.show()
        self.bank.prewarm()
        QTimer.singleShot(40, self.start_walk)

    def cancel(self):
        """立刻收摊。"""
        self._enter("done")
        self._step_timer.stop()
        self._confirm_timer.stop()
        self._ring_timer.stop()
        self.choices.hide()
        self.bubble.hide()
        self.pet.stop()
        self.audio.stop()
        self.close()

    # ---------- 属性：脚底位置，走路动画改的就是它 ----------

    def _get_feet_x(self):
        return self._feet_x

    def _set_feet_x(self, x):
        self._feet_x = float(x)
        self._place_pet()

    feet_x = pyqtProperty(float, fget=_get_feet_x, fset=_set_feet_x)

    def _place_pet(self):
        if not self.pet.clip:
            return
        ax, ay = self.bank.anchor(self.pet.clip)
        self.pet.move(round(self._feet_x - ax), round(self._feet_y + self._bob - ay))

    def _set_clip(self, name, flip=None):
        self.pet.set_clip(name, flip)
        self._place_pet()

    # ---------- 资源 ----------

    def _load_file_icon(self):
        pm = None
        if self.target_file and not self.demo:
            try:
                icon = QFileIconProvider().icon(QFileInfo(self.target_file))
                pm = icon.pixmap(QSize(ICON_SIZE, ICON_SIZE))
            except Exception as e:
                log(f"[naiwa] icon provider failed: {e}")
        if pm is None or pm.isNull():
            pm = self.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon).pixmap(QSize(ICON_SIZE, ICON_SIZE))
        if pm.width() != ICON_SIZE or pm.height() != ICON_SIZE:
            pm = pm.scaled(ICON_SIZE, ICON_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                           Qt.TransformationMode.SmoothTransformation)
        self.file_icon.setPixmap(pm)

    def _after(self, ms, fn):
        self._next_fn = fn
        self._step_timer.start(int(ms))

    def _run_next(self):
        fn, self._next_fn = self._next_fn, None
        if fn is not None and self.phase != "done":
            fn()

    # ---------- 1. 跑进来 ----------

    def start_walk(self):
        self._enter("walk")
        w, h = self.screen_geo.width(), self.screen_geo.height()
        tx, ty = self.target_local.x(), self.target_local.y()

        self.from_left = tx < w / 2
        stand_x = tx - self.gap if self.from_left else tx + self.gap
        stand_x = clamp(stand_x, self.body_w / 2 + 12, w - self.body_w / 2 - 12)

        # 保证问话时（帧高 700px）头顶不会跑到屏幕外面
        need_top = round(700 * self.scale) + 10
        self._feet_y = float(clamp(ty + FEET_DROP, need_top, h - 56))
        self._feet_x = -self.body_w / 2 - 70 if self.from_left else w + self.body_w / 2 + 70
        self._bob = 0
        self._set_clip("walk", flip=self.from_left)
        self.pet.frameChanged.connect(self._on_walk_frame)
        self.pet.show()
        self.pet.raise_()
        self.pet.play(fps=12, loops=-1)

        self._stand_x = float(stand_x)
        self._flip_file = tx > stand_x   # 文件在奶蛙右边 → 朝右 = 镜像
        dist = abs(self._stand_x - self._feet_x)
        move = QPropertyAnimation(self, b"feet_x")
        move.setDuration(int(clamp(dist / WALK_SPEED, 0.9, 3.3) * 1000))
        move.setStartValue(float(self._feet_x))
        move.setEndValue(float(self._stand_x))
        move.setEasingCurve(QEasingCurve.Type.Linear)
        move.finished.connect(self.start_short_laugh)
        move.start()
        self._anims.append(move)

    def _on_walk_frame(self, idx):
        self._bob = -4 if idx % 4 in (1, 2) else 0
        self._place_pet()

    # ---------- 2. 先笑 1~3 秒 ----------

    def _set_walk_bob(self, on):
        try:
            self.pet.frameChanged.disconnect(self._on_walk_frame)
        except TypeError:
            pass
        if on:
            self.pet.frameChanged.connect(self._on_walk_frame)

    def start_short_laugh(self):
        self._enter("laugh1")
        self._set_walk_bob(False)
        self._bob = 0
        self._place_pet()
        self._set_clip("laugh", flip=self._flip_file)
        self.pet.play(fps=30, loops=-1)
        self.audio.play_laugh()
        self._after(self.rng.uniform(1.1, 2.7) * 1000, self.start_ask)

    # ---------- 3. 指向 + 歪头 + 问「是它吗？」 ----------

    def start_ask(self):
        self._enter("ask")
        self.pet.stop()
        self.audio.stop()
        self._set_clip("ask", flip=self._flip_file)
        self.bubble.setText(ASK_TEXTS[0])
        self._show_bubble_above()
        self._ring_center = QPoint(self.target_local)
        self._ring_visible = True
        self._ring_t0 = time.monotonic()
        self._ring_timer.start()
        QTimer.singleShot(260, self._show_choices)
        self._confirm_timer.start(CONFIRM_TIMEOUT_MS)
        if self.demo:
            QTimer.singleShot(2000, self.accept)

    def _show_choices(self):
        if self.phase != "ask":
            return
        fx = self.screen_geo.left() + self._feet_x
        fy = self.screen_geo.top() + self._feet_y
        self.choices.show_below(fx, fy + 6, self.screen_geo)

    def _show_bubble_above(self):
        fx = self.screen_geo.left() + self._feet_x
        top = self.screen_geo.top() + self.pet.y() + round(8 * self.scale)
        self.bubble.show_above(fx, top, self.screen_geo)

    # ---------- 4a. 是：再笑几秒 → 吃掉 ----------

    def accept(self):
        if self.phase != "ask":
            return
        self._confirm_timer.stop()
        self.choices.hide()
        self.bubble.hide()
        self._ring_visible = False
        self._ring_timer.stop()
        self.update()
        self.phase = "laugh2"
        self.phaseChanged.emit("laugh2")
        self._set_clip("laugh", flip=self._flip_file)
        self.pet.play(fps=30, loops=-1)
        self.audio.play_laugh()
        self._spawn_has()
        self._after(self.rng.uniform(2.6, 3.8) * 1000, self.start_eat)

    def start_eat(self):
        self._enter("eat")
        self.pet.stop()
        self.audio.stop()
        # 用 repo 原版 drag.nwp 的 0~18 帧：闭嘴 → 慢慢张大嘴（眼睛是正常的，不是大笑脸）
        self._set_clip("eat_open", flip=self._flip_file)
        self.pet.play(fps=15, loops=1)
        self._after(300, self._fly_file)

    def _fly_file(self):
        """临时文件图标从原来的位置飞进嘴里。"""
        anchor = self.bank.anchor("eat_open")
        mouth_x = self._feet_x
        mouth_y = self._feet_y - anchor[1] + round(MOUTH_Y * self.scale)
        start = QRect(int(self.target_local.x() - ICON_SIZE / 2), int(self.target_local.y() - ICON_SIZE / 2),
                      ICON_SIZE, ICON_SIZE)
        end = QRect(int(mouth_x - 8), int(mouth_y - 8), 16, 16)
        self.file_icon.setGeometry(start)
        self.file_icon.show()
        self.file_icon.raise_()

        geo = QPropertyAnimation(self.file_icon, b"geometry")
        geo.setDuration(650)
        geo.setStartValue(start)
        geo.setEndValue(end)
        geo.setEasingCurve(QEasingCurve.Type.InCubic)
        geo.finished.connect(self.start_chew)
        geo.start()
        self._anims.append(geo)

    def start_chew(self):
        """闭嘴/张嘴交替 3 次，做咀嚼；嚼完再真正删除文件。"""
        self._enter("chew")
        self.file_icon.hide()
        self._set_clip("eat_chew", flip=self._flip_file)
        self.pet.play(fps=12, loops=1)
        self._after(CHEW_MS, self.swallow)

    def swallow(self):
        self._enter("swallow")
        self.file_icon.hide()
        ok = True
        if self.target_file and not self.demo:
            try:
                from send2trash import send2trash
                if os.path.exists(self.target_file):
                    send2trash(self.target_file)
                    log(f"[naiwa] ate: {self.target_file}")
                else:
                    ok = False
            except Exception as e:
                log(f"[naiwa] delete failed: {e}")
                ok = False

        if ok:
            self._set_clip("idle", flip=self._flip_file)
            self.bubble.setText(self.rng.choice(FULL_TEXTS))
        else:
            self._set_clip("idle", flip=self._flip_file)
            self.bubble.setText(self.rng.choice(FAIL_TEXTS))
        self._show_bubble_above()
        self._after(1000, self.leave)

    # ---------- 4b. 不是：说一句，走人 ----------

    def decline(self, quiet=False):
        if self.phase != "ask":
            return
        self._enter("decline")
        self._confirm_timer.stop()
        self._step_timer.stop()
        self.choices.hide()
        self._ring_visible = False
        self._ring_timer.stop()
        self.update()
        self.pet.stop()
        # 原版 feed.nwp 的语义就是“被打扰后发蔫 1 秒”，用在这里回应「不是」比站着发呆更合适
        self._set_clip("feed", flip=self._flip_file)
        self.bubble.setText("等太久了，先走了～" if quiet else self.rng.choice(BYE_TEXTS))
        self._show_bubble_above()
        self._after(1100, self.leave)

    # ---------- 5. 跑出屏幕 ----------

    def leave(self):
        self._enter("leave")
        self.bubble.hide()
        self._ring_visible = False
        self.update()
        self._bob = 0
        go_left = self._feet_x < self.screen_geo.width() / 2
        self._set_clip("walk", flip=not go_left)
        self._set_walk_bob(True)
        self.pet.play(fps=12, loops=-1)
        end_x = -self.body_w / 2 - 80 if go_left else self.screen_geo.width() + self.body_w / 2 + 80
        dist = abs(end_x - self._feet_x)
        move = QPropertyAnimation(self, b"feet_x")
        move.setDuration(int(clamp(dist / (WALK_SPEED * 1.3), 0.9, 2.2) * 1000))
        move.setStartValue(float(self._feet_x))
        move.setEndValue(float(end_x))
        move.setEasingCurve(QEasingCurve.Type.InQuad)
        move.finished.connect(self.finish)
        move.start()
        self._anims.append(move)

    def finish(self):
        if self.phase == "done":
            return
        self._enter("done")
        self._step_timer.stop()
        self._confirm_timer.stop()
        self._ring_timer.stop()
        self.pet.stop()
        self.choices.hide()
        self.bubble.hide()
        self.file_icon.hide()
        self.audio.stop()
        self.close()
        self.done.emit()

    # ---------- 小花样 ----------

    def _spawn_has(self):
        """大笑时头顶往上飘几个「哈」。"""
        fx = self.screen_geo.left() + self._feet_x
        base = self.mapFromGlobal(QPoint(int(fx), self.screen_geo.top() + self.pet.y()))
        for i in range(self.rng.randint(4, 6)):
            QTimer.singleShot(i * 170, lambda i=i: self._float_one_ha(base))

    def _float_one_ha(self, base):
        if self.phase != "laugh2":
            return
        text = self.rng.choice(("哈", "哈", "哈哈"))
        size = self.rng.randint(16, 28)
        font = QFont(UI_FONT_FAMILIES, size, QFont.Weight.Bold)
        fm = QFontMetrics(font)
        pad = 6
        w, h = fm.horizontalAdvance(text) + pad * 2, fm.height() + pad * 2
        from PyQt6.QtGui import QPixmap
        pm = QPixmap(int(w * self.dpr), int(h * self.dpr))
        pm.setDevicePixelRatio(self.dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setFont(font)
        p.setPen(QPen(QColor(255, 255, 255, 230), 3.2))
        p.setBrush(QColor(58, 46, 0, 255))
        path = QPainterPath()
        path.addText(pad, pad + fm.ascent(), font, text)
        p.drawPath(path)
        p.end()

        lbl = QLabel(self)
        lbl.setPixmap(pm)
        lbl.setFixedSize(int(w), int(h))
        lbl.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        eff = QGraphicsOpacityEffect(lbl)
        lbl.setGraphicsEffect(eff)
        start = QPoint(int(base.x() + self.rng.uniform(-0.55, 0.55) * self.body_w) - int(w / 2),
                       int(base.y() + self.rng.uniform(-20, 20)) - int(h / 2))
        lbl.move(start)
        lbl.show()
        lbl.raise_()

        move = QPropertyAnimation(lbl, b"pos", self)
        move.setDuration(900)
        move.setStartValue(start)
        move.setEndValue(start + QPoint(self.rng.randint(-24, 24), -self.rng.randint(90, 150)))
        move.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade = QPropertyAnimation(eff, b"opacity", self)
        fade.setDuration(900)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.finished.connect(lbl.deleteLater)
        move.start()
        fade.start()

    def _hand_point(self):
        c = self.bank.info("ask")
        hx, hy = c.get("hand", (100, 150))
        if self._flip_file:
            hx = c["w"] - hx
        return QPointF(self.pet.x() + hx * self.scale, self.pet.y() + hy * self.scale)

    def paintEvent(self, event):
        if not self._ring_visible:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = time.monotonic() - self._ring_t0
        pulse = 1.0 + 0.055 * math.sin(t * 6.0)
        side = (ICON_SIZE + 22) * pulse
        center = QPointF(self._ring_center)
        rect = QRect(int(center.x() - side / 2), int(center.y() - side / 2), int(side), int(side))

        # 从指尖拉一条虚线小箭头到文件上，明确“指的是这个”
        hand = self._hand_point()
        out = 1 if self._flip_file else -1
        cx = max(hand.x(), center.x()) + 42 if out > 0 else min(hand.x(), center.x()) - 42
        ctrl = QPointF(cx, (hand.y() + center.y()) / 2)
        dx, dy = center.x() - ctrl.x(), center.y() - ctrl.y()
        length = max(1.0, math.hypot(dx, dy))
        tip = QPointF(center.x() - dx / length * 48, center.y() - dy / length * 48)
        path = QPainterPath(hand)
        path.quadTo(ctrl, tip)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(28, 30, 36, 90), 4.4))
        p.drawPath(path)
        pen = QPen(QColor(255, 213, 74, 225), 2.2)
        pen.setDashPattern([4.0, 4.5])
        p.setPen(pen)
        p.drawPath(path)

        # 箭头
        ang = math.atan2(dy, dx)
        p.setPen(QPen(QColor(255, 213, 74, 235), 2.2))
        for delta in (0.42, -0.42):
            a = ang + math.pi + delta
            p.drawLine(tip, QPointF(tip.x() + math.cos(a) * 13, tip.y() + math.sin(a) * 13))

        # 文件周围的脉冲框
        p.setPen(QPen(QColor(28, 30, 36, 110), 4.4))
        p.drawRoundedRect(rect, 16, 16)
        p.setPen(QPen(QColor(255, 213, 74, 235), 2.4))
        p.drawRoundedRect(rect.adjusted(2, 2, -2, -2), 14, 14)
        p.end()
