"""开发用：走路阶段每 50ms 抓一次奶蛙所在区域，看它什么时候真的出现在屏幕上。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from PIL import ImageGrab  # noqa: E402
from PyQt6.QtCore import QElapsedTimer, QPoint, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from naiwa_deleter.app import NaiwaDeleter  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "walk_probe.log")
fh = open(OUT, "w", encoding="utf-8")


def main():
    app = QApplication(sys.argv)
    T = QElapsedTimer()
    T.start()
    w = NaiwaDeleter(None, QPoint(700, 420), demo=True, seed=3)
    w.done.connect(app.quit)
    dpr = app.primaryScreen().devicePixelRatio()
    w.start()

    def grab(i):
        x, y = int(w.pet.x() * dpr), int(w.pet.y() * dpr)
        wpx, hpx = int(w.pet.width() * dpr), int(w.pet.height() * dpr)
        left, right = max(0, x), min(1920, x + wpx)
        yellow = 0
        if w.phase == "walking" and right - left > 4:
            img = np.array(ImageGrab.grab(bbox=(left, y, right, y + hpx))).astype(int)
            yellow = int(((img[:, :, 0] > 150) & (img[:, :, 1] > 120) & (img[:, :, 2] < 120)).sum())
        fh.write(f"t={T.elapsed()/1000:.2f} phase={w.phase} petx={w.pet.x()} frame={w.pet.current_frame} yellow={yellow}\n")
        fh.flush()
        if i < 30:
            QTimer.singleShot(50, lambda: grab(i + 1))

    QTimer.singleShot(0, lambda: grab(0))
    QTimer.singleShot(2000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
