"""一次「奶蛙吃文件」表演。

动作和节奏参考 `repo/win-x64`（奶蛙吃文件 0.10.5）：

    走路 60 帧 → 落地 31 帧 → 看文件 8 帧 → 大笑 87 帧 →
    转身 28 帧 → 询问 36 帧 → 吃 122 帧 → 打嗝 43 帧 →
    得意 60 帧 → 起跑 10 帧 → 跑走 8 帧

和参考版不同，这里仍然保留「选择是之后再笑几秒」这一小段，因为这是
最初需求里明确要求的；常驻托盘、队列、25s 超时和删除失败反馈也继续保留。
"""
import json
import math
import os
import random
import time

from PyQt6.QtCore import QFileInfo, QPoint, QRect, QSize, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QCursor, QGuiApplication, QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QFileIconProvider, QStyle, QWidget

from .audio import Audio
from .clips import ClipBank
from .resources import asset, log
from .widgets import AskCard, Bubble

PET_SCALE = 0.42          # 400x446 画布下，人物约 161px 高
STAND_GAP_EXTRA = 14      # 奶蛙身体和文件图标之间留的空隙
FEET_DROP = 48            # 脚底落在文件图标中心下面多少
ICON_SIZE = 52            # 吃掉时显示的临时文件图标边长
ASK_TIMEOUT_MS = 25000    # 常驻版保留的确认超时
SECOND_LAUGH_SECONDS = 2.9

WALK_START = 0.0
LAND_START = 2.2
LOOK_START = 2.75
LAUGH_START = 2.99
TURN_START = 5.89
ASK_START = 6.823333333333334
WALK_PERIOD = 1.1
LAUGH_SECONDS = 2.9
TURN_SECONDS = 0.9333333333333333
EAT_SECONDS = 122.0 / 30.0
BURP_SECONDS = 43.0 / 30.0
ENCORE_SECONDS = 2.0
LAUNCH_SECONDS = 10.0 / 30.0
RUN_SECONDS = 1.6333333333333333

ASK_TEXTS = ("是它吗？",)
TIMEOUT_TEXT = "等太久了，先走了～"
FAIL_TEXT = "呃，没吃动…"


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _ease_in_out(v):
    v = _clamp(v, 0.0, 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * v)


def _smooth(v):
    v = _clamp(v, 0.0, 1.0)
    return v * v * (3 - 2 * v)


class NaiwaDeleter(QWidget):
    done = pyqtSignal()
    phaseChanged = pyqtSignal(str)

    def __init__(self, target_file=None, target_pos=None, demo=False, seed=None):
        super().__init__()
        self.target_file = target_file
        self.demo = demo
        self.rng = random.Random(seed)
        self.phase = "idle"

        screen = QGuiApplication.screenAt(target_pos or QCursor.pos()) or QGuiApplication.primaryScreen()
        self.screen_geo = screen.geometry()
        self.work_geo = screen.availableGeometry()
        self.dpr = screen.devicePixelRatio()
        self.target_pos = QPoint(target_pos) if target_pos is not None else self.screen_geo.center()
        self.target_local = self.target_pos - self.screen_geo.topLeft()

        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        transparent_input = getattr(Qt.WindowType, "WindowTransparentForInput", None)
        if transparent_input is not None:
            flags |= transparent_input
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if hasattr(Qt.WidgetAttribute, "WA_MacAlwaysShowToolWindow"):
            # macOS 上透明 Tool 窗口的兼容开关；在 Windows 上属性存在但无副作用
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
        self.setGeometry(self.screen_geo)

        self.bank = ClipBank(scale=PET_SCALE, dpr=self.dpr, root=asset("naiwa_win64"))
        self.scale = self.bank.scale
        self.canvas_w, self.canvas_h = self.bank.logical_size("idle")
        self.body_w = round(193 * self.scale)
        self.gap = round(self.body_w / 2 + ICON_SIZE / 2 + STAND_GAP_EXTRA)

        self.meal = []
        try:
            with open(asset("naiwa_win64", "meal.json"), encoding="utf-8") as f:
                self.meal = json.load(f)
        except Exception as e:
            log(f"[naiwa] meal.json load failed: {e}")

        self._clip = "idle"
        self._clip_index = 0
        self._flip = False
        self._feet_x = 0.0
        self._feet_y = 0.0
        self._start_x = 0.0
        self._stand_x = 0.0
        self._walk_from_left = True
        self._flip_ask = False
        self._file_visible = True
        self._file_pm = self._make_file_icon()
        self._file_name = os.path.basename(target_file) if target_file and not demo else "测试文件.txt"

        self.ask_card = AskCard(ASK_TEXTS[0], self._file_name)
        self.ask_card.accepted.connect(self.accept)
        self.ask_card.declined.connect(self.decline)
        self.bubble = Bubble("")
        self.bubble.hide()

        self.audio = Audio()

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(15)
        self._timer.timeout.connect(self._tick)

        self._t0 = 0.0
        self._answered = None           # None / "yes" / "no"
        self._answer_time = 0.0
        self._asking = False
        self._ask_time = 0.0
        self._ask_card_shown = False
        self._demo_timer_armed = False
        self._played = set()
        self._run_cue_index = -1
        self._trashed = False
        self._failed = False
        self._failure_shown = False

        self._eat_at = 0.0
        self._burp_at = 0.0
        self._encore_at = 0.0
        self._exit_at = 0.0
        self._run_at = 0.0
        self._close_at = 0.0
        self._decline_at = 0.0

    # ---------- 对外 ----------

    def start(self):
        self.show()
        self.bank.prewarm()
        self._setup_goals()
        self._t0 = time.monotonic()
        self._timer.start()
        self._set_clip("walk", 0, True)
        self.update()

    def cancel(self):
        self.phase = "done"
        self._timer.stop()
        self.ask_card.hide()
        self.bubble.hide()
        self.audio.stop()
        self.close()

    def closeEvent(self, event):
        self._timer.stop()
        self.ask_card.hide()
        self.bubble.hide()
        super().closeEvent(event)

    # ---------- 资源 ----------

    def _make_file_icon(self):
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
        pm.setDevicePixelRatio(1.0)
        return pm

    def _set_clip(self, name, index=0, flip=None):
        self._clip = name
        self._clip_index = max(0, int(index))
        if flip is not None:
            self._flip = bool(flip)

    @staticmethod
    def _frame_index(elapsed, duration, count):
        if duration <= 0:
            return count - 1
        return _clamp(int(elapsed / duration * count), 0, count - 1)

    # ---------- 时间线 ----------

    def _tick(self):
        if self.phase == "done":
            return
        now = time.monotonic()
        t = now - self._t0
        if self._answered is None:
            self._timeline_unanswered(t, now)
        elif self._answered == "yes":
            self._timeline_yes(t, now)
        else:
            self._timeline_no(t, now)
        self.update()

    def _play_on(self, key, at, name, now):
        if now >= at and key not in self._played:
            self._played.add(key)
            self.audio.play(name)

    def _timeline_unanswered(self, t, now):
        # 0 ~ 2.2：走路；2.2 ~ 2.75：收步落地；2.75 ~ 2.99：看文件
        if t < LAND_START:
            self._set_phase("walk")
            p = _ease_in_out(t / LOOK_START) if LOOK_START else 1.0
            self._feet_x = self._start_x + (self._stand_x - self._start_x) * p
            idx = self._frame_index((t % WALK_PERIOD) / WALK_PERIOD, 1.0, self.bank.info("walk")["count"])
            self._set_clip("walk", idx, self._walk_from_left)
        elif t < LOOK_START:
            self._set_phase("land")
            p = _ease_in_out(t / LOOK_START)
            self._feet_x = self._start_x + (self._stand_x - self._start_x) * p
            idx = self._frame_index((t - LAND_START) / (LOOK_START - LAND_START), 1.0,
                                    self.bank.info("land")["count"])
            self._set_clip("land", idx, self._walk_from_left)
        elif t < LAUGH_START:
            self._set_phase("look")
            self._set_clip("look", self._frame_index(t - LOOK_START, LAUGH_START - LOOK_START,
                                                     self.bank.info("look")["count"]), self._flip_ask)
        elif t < TURN_START:
            self._set_phase("laugh")
            self._set_clip("laugh", self._frame_index(t - LAUGH_START, LAUGH_SECONDS,
                                                      self.bank.info("laugh")["count"]), self._flip_ask)
        elif t < ASK_START:
            self._set_phase("turn")
            self._set_clip("turn", self._frame_index(t - TURN_START, TURN_SECONDS,
                                                     self.bank.info("turn")["count"]), self._flip_ask)
        else:
            self._set_phase("ask")
            if not self._asking:
                self._asking = True
                self._ask_time = now
                self._show_ask_card()
            self._set_clip("ask", self._frame_index(t - ASK_START, 1.2,
                                                    self.bank.info("ask")["count"]), self._flip_ask)
            if self.demo and not self._demo_timer_armed:
                self._demo_timer_armed = True
                QTimer.singleShot(2200, self.accept)
            if self._asking and now - self._ask_time > ASK_TIMEOUT_MS / 1000:
                self.decline(quiet=True)

        self._feet_x = _clamp(self._feet_x, -self.canvas_w / 2 - 80,
                              self.screen_geo.width() + self.canvas_w / 2 + 80)
        self._play_on("step-1", 0.55, "step", now)
        self._play_on("step-2", 1.10, "step-other", now)
        self._play_on("step-3", 1.65, "step", now)
        self._play_on("step-4", 2.20, "step-other", now)
        self._play_on("step-heavy", 2.75, "step-heavy", now)
        self._play_on("laugh-1", LAUGH_START, "laugh", now)
        self._play_on("question", ASK_START, "question", now)

    def _timeline_yes(self, t, now):
        if now < self._eat_at:
            self._set_phase("laugh2")
            self._set_clip("laugh", self._frame_index(now - self._answer_time, SECOND_LAUGH_SECONDS,
                                                      self.bank.info("laugh")["count"]), self._flip_ask)
        elif now < self._burp_at:
            self._set_phase("eat")
            idx = self._frame_index(now - self._eat_at, EAT_SECONDS, self.bank.info("eat")["count"])
            self._set_clip("eat", idx, self._flip_ask)
            self._file_visible = now < self._eat_at + 1.0
            self._trash_once(now)
            self._play_on("suck", self._eat_at + 0.74, "suck", now)
            self._play_on("chew-1", self._eat_at + 1.72, "chew-1", now)
            self._play_on("chew-2", self._eat_at + 2.27, "chew-2", now)
            self._play_on("chew-3", self._eat_at + 2.87, "chew-3", now)
            self._play_on("gulp", self._eat_at + 3.54, "gulp", now)
        elif now < self._encore_at:
            self._set_phase("burp")
            self._set_clip("burp", self._frame_index(now - self._burp_at, BURP_SECONDS,
                                                     self.bank.info("burp")["count"]), self._flip_ask)
            self._file_visible = False
            self._play_on("burp", self._burp_at + 0.25, "burp", now)
        elif now < self._exit_at:
            self._set_phase("encore")
            self._set_clip("encore", self._frame_index(now - self._encore_at, ENCORE_SECONDS,
                                                       self.bank.info("encore")["count"]), self._flip_ask)
            self._play_on("encore", self._encore_at, "encore", now)
        elif now < self._run_at:
            self._set_phase("launch")
            self._set_clip("launch", self._frame_index(now - self._exit_at, LAUNCH_SECONDS,
                                                       self.bank.info("launch")["count"]), self._flip_ask)
        elif now < self._close_at:
            self._set_phase("run")
            idx = int((now - self._run_at) * 30) % self.bank.info("run")["count"]
            go_left = self._stand_x < self.screen_geo.width() / 2
            self._set_clip("run", idx, not go_left)
            p = _ease_in_out((now - self._run_at) / RUN_SECONDS)
            end_x = -self.canvas_w / 2 - 80 if go_left \
                else self.screen_geo.width() + self.canvas_w / 2 + 80
            self._feet_x = self._stand_x + (end_x - self._stand_x) * p
            self._play_run_cues(now)
        else:
            self.finish()

    def _timeline_no(self, t, now):
        # 参考版确认“不是”后只停留很短，然后 launch/run 离场；这里保留同样的节奏。
        if now < self._decline_at + 0.25:
            self._set_phase("decline")
            self._set_clip("ask", self.bank.info("ask")["count"] - 1, self._flip_ask)
        elif now < self._run_at:
            self._set_phase("launch")
            self._set_clip("launch", self._frame_index(now - self._exit_at, LAUNCH_SECONDS,
                                                       self.bank.info("launch")["count"]), self._flip_ask)
        elif now < self._close_at:
            self._set_phase("run")
            idx = int((now - self._run_at) * 30) % self.bank.info("run")["count"]
            go_left = self._stand_x < self.screen_geo.width() / 2
            self._set_clip("run", idx, not go_left)
            p = _ease_in_out((now - self._run_at) / RUN_SECONDS)
            end_x = -self.canvas_w / 2 - 80 if go_left \
                else self.screen_geo.width() + self.canvas_w / 2 + 80
            self._feet_x = self._stand_x + (end_x - self._stand_x) * p
            self._play_run_cues(now)
        else:
            self.finish()

    def _play_run_cues(self, now):
        for i in range(8):
            at = self._run_at + i * 0.2666666667
            if now >= at and f"run-{i}" not in self._played:
                self._played.add(f"run-{i}")
                self.audio.play("step" if i % 2 == 0 else "step-other")

    # ---------- 布局 ----------

    def _set_phase(self, name):
        if name != self.phase:
            self.phase = name
            self.phaseChanged.emit(name)

    def _setup_goals(self):
        w = self.screen_geo.width()
        tx, ty = self.target_local.x(), self.target_local.y()
        left_stand = tx - self.gap
        right_stand = tx + self.gap
        if left_stand >= self.canvas_w / 2 + 10:
            self._stand_x = left_stand
            self._walk_from_left = True
        else:
            self._stand_x = right_stand
            self._walk_from_left = False
        self._stand_x = _clamp(self._stand_x, self.canvas_w / 2 + 10, w - self.canvas_w / 2 - 10)
        self._flip_ask = tx > self._stand_x
        top_need = self.work_geo.top() - self.screen_geo.top() + self.canvas_h + 8
        bottom_need = self.work_geo.bottom() - self.screen_geo.top() - 8
        self._feet_y = _clamp(ty + FEET_DROP, top_need, bottom_need)
        self._feet_x = -self.canvas_w / 2 - 80 if self._walk_from_left else w + self.canvas_w / 2 + 80
        self._start_x = self._feet_x

    # ---------- 确认 / 放弃 ----------

    def accept(self):
        if not self._asking or self._answered is not None:
            return
        now = time.monotonic()
        self._answered = "yes"
        self._answer_time = now
        self._asking = False
        self.ask_card.hide()
        self.audio.stop("question")
        self._eat_at = now + SECOND_LAUGH_SECONDS
        self._burp_at = self._eat_at + EAT_SECONDS
        self._encore_at = self._burp_at + BURP_SECONDS
        self._exit_at = self._encore_at + ENCORE_SECONDS
        self._run_at = self._exit_at + LAUNCH_SECONDS
        self._close_at = self._run_at + RUN_SECONDS
        self.audio.play("laugh")

    def decline(self, quiet=False):
        if self._answered is not None:
            return
        now = time.monotonic()
        self._answered = "no"
        self._asking = False
        self._ask_card_hide()
        self.audio.stop("question")
        self._decline_at = now
        self._exit_at = now + 0.25
        self._run_at = self._exit_at + LAUNCH_SECONDS
        self._close_at = self._run_at + RUN_SECONDS
        self._file_visible = True
        if quiet:
            self.bubble.setText(TIMEOUT_TEXT)
            self._show_bubble_above()

    def _ask_card_hide(self):
        self.ask_card.hide()

    def _show_ask_card(self):
        if self._ask_card_shown:
            self.ask_card.raise_()
            return
        self._ask_card_shown = True
        pet_rect = QRect(
            int(self.screen_geo.left() + self._feet_x - self.canvas_w / 2),
            int(self.screen_geo.top() + self._feet_y - self.canvas_h),
            int(self.canvas_w),
            int(self.canvas_h),
        )
        target_global = QPoint(self.screen_geo.left() + self.target_local.x(),
                               self.screen_geo.top() + self.target_local.y())
        self.ask_card.show_beside(pet_rect, self.work_geo, target_global)

    def _show_bubble_above(self):
        center_x = self.screen_geo.left() + self._feet_x
        top = self.screen_geo.top() + self._feet_y - self.canvas_h + 8
        self.bubble.show_above(center_x, top, self.work_geo)

    # ---------- 删除 ----------

    def _trash_once(self, now):
        if self._trashed or now < self._eat_at + 1.0:
            return
        self._trashed = True
        if self.target_file and not self.demo:
            try:
                from send2trash import send2trash
                if not os.path.exists(self.target_file):
                    raise FileNotFoundError(self.target_file)
                send2trash(self.target_file)
                log(f"[naiwa] ate: {self.target_file}")
            except Exception as e:
                self._failed = True
                log(f"[naiwa] delete failed: {e}")
                self.bubble.setText(FAIL_TEXT)
                self._show_bubble_above()
                self._failure_shown = True

    # ---------- 完成 ----------

    def finish(self):
        if self.phase == "done":
            return
        self.phase = "done"
        self._timer.stop()
        self.ask_card.hide()
        self.bubble.hide()
        self.audio.stop()
        self.close()
        self.done.emit()

    # ---------- 绘制 ----------

    def _draw_pm(self, p, pm, x, y, w, h, flip):
        if pm is None or pm.isNull():
            return
        if flip:
            p.save()
            p.translate(x + w, y)
            p.scale(-1.0, 1.0)
            p.drawPixmap(0, 0, pm)
            p.restore()
        else:
            p.drawPixmap(QPoint(round(x), round(y)), pm)

    def _file_pos(self, now):
        """按参考版 meal.json 让文件图标跟随每一帧，1 秒后消失。"""
        if not self._file_visible:
            return None
        if self._answered != "yes" or now < self._eat_at + 0.1:
            return self.target_local.x(), self.target_local.y()
        if now >= self._eat_at + 1.0 or not self.meal:
            return None
        idx = _clamp(int((now - self._eat_at) / EAT_SECONDS * len(self.meal)), 0,
                     len(self.meal) - 1)
        try:
            file_path = self.meal[idx]["file"]
            painter = _smooth((now - self._eat_at - 0.1) / 0.36)
            sign = -1.0 if self._flip_ask else 1.0
            path_x = self._feet_x + sign * file_path[0] * self.canvas_h
            path_y = self._feet_y - file_path[1] * self.canvas_h
            start_x, start_y = self.target_local.x(), self.target_local.y()
            x = start_x + (path_x - start_x) * painter
            y = start_y + (path_y - start_y) * painter
            return x, y
        except Exception:
            return None

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        c = self.bank.info(self._clip)
        ax, ay = self.bank.anchor(self._clip)
        x = self._feet_x - ax
        y = self._feet_y - ay
        pm = self.bank.frame(self._clip, self._clip_index, False)
        self._draw_pm(p, pm, x, y, self.canvas_w, self.canvas_h, self._flip)

        # 指向手臂：参考版把 point-arm 单独叠在 ask 上
        if self._clip == "ask":
            try:
                arm = self.bank.image("point-arm.png", self._flip)
                self._draw_pm(p, arm, x, y, self.canvas_w, self.canvas_h, False)
            except Exception:
                pass

        pos = self._file_pos(time.monotonic())
        if pos is not None:
            p.drawPixmap(QPoint(round(pos[0] - ICON_SIZE / 2), round(pos[1] - ICON_SIZE / 2)),
                         self._file_pm)

        # 吃到一半时叠加前景手，挡住嘴巴，和参考版一致
        if self._clip == "eat" and 8 <= self._clip_index <= 29:
            try:
                front = self.bank.image("meal_front/%04d.png" % self._clip_index, self._flip)
                self._draw_pm(p, front, x, y, self.canvas_w, self.canvas_h, False)
            except Exception:
                pass
        p.end()
