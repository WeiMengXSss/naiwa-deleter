"""奶蛙帧序列：从 assets/naiwa_win64/ 按需读帧、缩放、镜像，并做缓存。

manifest.json 里每个动作都带统一画布尺寸和脚底锚点（ax, ay）；
参考版 win-x64 的素材是 400×446，脚底锚点在 422/446，和旧素材分开存放。
"""
import json
import os
from collections import OrderedDict

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QPainter, QPixmap, QTransform
from PyQt6.QtWidgets import QWidget

from .resources import asset, log

CACHE_FRAMES = 600


class ClipBank:
    def __init__(self, scale, dpr=1.0, root=None):
        self.root = root or asset("naiwa_win64")
        self.scale = scale
        self.dpr = dpr
        with open(os.path.join(self.root, "manifest.json"), encoding="utf-8") as f:
            self.manifest = json.load(f)
        self.clips = self.manifest["clips"]
        self._cache = OrderedDict()

    def info(self, name):
        return self.clips[name]

    def logical_size(self, name):
        c = self.clips[name]
        return round(c["w"] * self.scale), round(c["h"] * self.scale)

    def anchor(self, name):
        c = self.clips[name]
        return c["ax"] * self.scale, c["ay"] * self.scale

    def frame(self, name, index, flip=False):
        c = self.clips[name]
        index = max(0, min(c["count"] - 1, int(index)))
        key = (name, index, bool(flip))
        hit = self._cache.get(key)
        if hit is not None:
            self._cache.move_to_end(key)
            return hit

        path = os.path.join(self.root, c["dir"], "%04d.png" % index)
        pm = QPixmap(path)
        if pm.isNull():
            raise FileNotFoundError("缺少奶蛙素材: %s" % path)
        # 参考版按“高度”缩放到统一人物身高，再按原图宽高比算宽度。
        # encore / launch / run 的原图是 576×446，不能强行压成 400×446，
        # 否则人物在吃完和跑走阶段会被横向压扁。
        h = max(1, round(pm.height() * self.scale * self.dpr))
        w = max(1, round(pm.width() * self.scale * self.dpr))
        pm = pm.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        if flip:
            pm = pm.transformed(QTransform().scale(-1, 1), Qt.TransformationMode.SmoothTransformation)
        pm.setDevicePixelRatio(self.dpr)

        self._cache[key] = pm
        while len(self._cache) > CACHE_FRAMES:
            self._cache.popitem(last=False)
        return pm

    def image(self, relpath, flip=False):
        """按画布比例读取单张覆盖层（point-arm / meal-front）。"""
        key = ("image", relpath, bool(flip))
        hit = self._cache.get(key)
        if hit is not None:
            self._cache.move_to_end(key)
            return hit
        path = os.path.join(self.root, relpath)
        pm = QPixmap(path)
        if pm.isNull():
            raise FileNotFoundError("缺少奶蛙素材: %s" % path)
        w = max(1, round(pm.width() * self.scale * self.dpr))
        h = max(1, round(pm.height() * self.scale * self.dpr))
        pm = pm.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        if flip:
            pm = pm.transformed(QTransform().scale(-1, 1), Qt.TransformationMode.SmoothTransformation)
        pm.setDevicePixelRatio(self.dpr)
        self._cache[key] = pm
        while len(self._cache) > CACHE_FRAMES:
            self._cache.popitem(last=False)
        return pm

    def image_size(self, relpath):
        pm = QPixmap(os.path.join(self.root, relpath))
        if pm.isNull():
            return None
        return round(pm.width() * self.scale), round(pm.height() * self.scale)

    def prewarm_names(self, names):
        """只预热指定动作；首屏先保证 walk/land/look 立刻可播。"""
        try:
            for name in names:
                c = self.clips[name]
                for i in range(c["count"]):
                    self.frame(name, i, False)
        except Exception as e:
            log(f"[naiwa] prewarm failed: {e}")

    def prewarm(self):
        """把全部动作帧按目标尺寸缓存好（用于测试/离线烘焙）。"""
        self.prewarm_names(tuple(self.clips.keys()))


class ClipView(QWidget):
    """只负责把当前帧画出来；位置由外面的 feet_x / feet_y 决定。"""

    frameChanged = pyqtSignal(int)
    finished = pyqtSignal()

    def __init__(self, bank, parent=None):
        super().__init__(parent)
        self.bank = bank
        self.clip = None
        self.flip = False
        self.index = 0
        self._loops_left = -1
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)   # Windows 默认粗计时器会把 33ms 拖到 ~46ms（30fps 变 21fps）
        self._timer.timeout.connect(self._tick)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_clip(self, name, flip=None):
        self._timer.stop()
        self.clip = name
        if flip is not None:
            self.flip = bool(flip)
        self.index = 0
        w, h = self.bank.logical_size(name)
        self.resize(w, h)
        self.update()

    def play(self, fps=12, loops=-1):
        if not self.clip:
            return
        self._loops_left = loops
        self.index = 0
        self.update()
        self.frameChanged.emit(0)
        self._timer.start(max(1, round(1000 / fps)))

    def stop(self):
        self._timer.stop()

    def _tick(self):
        count = self.bank.info(self.clip)["count"]
        self.index += 1
        if self.index >= count:
            if self._loops_left < 0:
                self.index = 0
            else:
                self._loops_left -= 1
                if self._loops_left <= 0:
                    self._timer.stop()
                    self.index = count - 1
                    self.update()
                    self.finished.emit()
                    return
                self.index = 0
        self.update()
        self.frameChanged.emit(self.index)

    def paintEvent(self, event):
        if not self.clip:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(0, 0, self.bank.frame(self.clip, self.index, self.flip))
        p.end()
