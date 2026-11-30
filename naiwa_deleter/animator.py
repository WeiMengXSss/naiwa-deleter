"""序列帧播放：一张精灵图按网格切开，按行取帧循环播放。

显示尺寸 = 原始格子尺寸 x scale（逻辑像素），再乘屏幕 DPR 得到实际像素，所以在高分屏上也是清晰的。
"""
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QTransform
from PyQt6.QtWidgets import QLabel


class SpriteSheet:
    """把一张 cols x rows 的精灵图切成帧；第 r 行第 c 帧的下标是 r * cols + c。"""

    def __init__(self, path, cols, rows):
        image = QImage(path)
        if image.isNull():
            raise FileNotFoundError(f"无法加载精灵图: {path}")
        self.cols = cols
        self.rows = rows
        self.pixmap = QPixmap.fromImage(image)
        self.frame_w = image.width() // cols
        self.frame_h = image.height() // rows
        self._cache = {}

    def frames_for(self, row, start, count, scale=1.0, dpr=1.0):
        """取某一行的连续帧，缩放到 scale x dpr。同样的参数只会切一次。"""
        key = (row, start, count, round(scale, 4), round(dpr, 4))
        if key in self._cache:
            return self._cache[key]
        w = max(1, round(self.frame_w * scale * dpr))
        h = max(1, round(self.frame_h * scale * dpr))
        frames = []
        for i in range(start, start + count):
            c, r = i % self.cols, i // self.cols
            f = self.pixmap.copy(c * self.frame_w, r * self.frame_h, self.frame_w, self.frame_h)
            f = f.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            f.setDevicePixelRatio(dpr)
            frames.append(f)
        self._cache[key] = frames
        return frames


class SpriteAnimator(QLabel):
    frameChanged = pyqtSignal(int)
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.frames = []
        self.current_frame = 0
        self.flip_horizontal = False
        self.dpr = 1.0
        self._loops_left = 1
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)

    def set_frames(self, frames, dpr=None):
        self.stop()
        self.frames = frames
        self.current_frame = 0
        if dpr is not None:
            self.dpr = dpr
        if frames:
            self.resize(frames[0].deviceIndependentSize().toSize())
            self._apply()

    def set_flip(self, flip):
        self.flip_horizontal = flip
        self._apply()

    def play(self, fps=10, loops=1):
        """loops=-1 表示一直循环。"""
        if not self.frames:
            return
        self._loops_left = loops
        self.current_frame = 0
        self._apply()
        self.frameChanged.emit(0)
        self.timer.start(max(1, int(1000 / fps)))

    def stop(self):
        self.timer.stop()

    def _tick(self):
        self.current_frame += 1
        if self.current_frame >= len(self.frames):
            if self._loops_left < 0:
                self.current_frame = 0
            else:
                self._loops_left -= 1
                if self._loops_left <= 0:
                    self.timer.stop()
                    self.finished.emit()
                    return
                self.current_frame = 0
        self._apply()
        self.frameChanged.emit(self.current_frame)

    def _apply(self):
        if not self.frames:
            return
        frame = self.frames[self.current_frame]
        if self.flip_horizontal:
            frame = frame.transformed(QTransform().scale(-1, 1), Qt.TransformationMode.SmoothTransformation)
            frame.setDevicePixelRatio(self.dpr)
        self.setPixmap(frame)
