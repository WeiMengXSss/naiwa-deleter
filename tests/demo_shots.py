"""开发用：按阶段截图，肉眼检查新流程（跑近 → 笑 → 指向问话 → 再笑 → 吃 → 跑走）。

    python tests/demo_shots.py                 # 演示，不删文件，自动点「是」
    python tests/demo_shots.py --delete 某个文件  # 真删（进回收站），自动点「是」
    python tests/demo_shots.py --pos 800 500    # 指定文件图标位置
    python tests/demo_shots.py --seed 3         # 固定随机节奏
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QPoint, QTimer  # noqa: E402
from PyQt6.QtGui import QCursor, QGuiApplication  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from naiwa_deleter.app import NaiwaDeleter  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "shots2")
os.makedirs(OUT, exist_ok=True)


def grab(name):
    QGuiApplication.primaryScreen().grabWindow(0).save(os.path.join(OUT, f"{name}.png"))


SHOTS = {
    "walk": ("1_walk", 550),
    "laugh1": ("2_laugh_short", 450),
    "ask": ("3_ask", 420),
    "laugh2": ("4_laugh_long", 450),
    "eat": ("5_eat", 700),
    "chew": ("5b_chew", 150),
    "swallow": ("6_full", 300),
    "leave": ("7_leave", 420),
}


def main():
    target = None
    if "--delete" in sys.argv:
        target = sys.argv[sys.argv.index("--delete") + 1]
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 5

    app = QApplication(sys.argv)
    if "--pos" in sys.argv:
        i = sys.argv.index("--pos")
        pos = QPoint(int(sys.argv[i + 1]), int(sys.argv[i + 2]))
    else:
        g = QGuiApplication.primaryScreen().geometry()
        pos = QPoint(int(g.width() * 0.62), int(g.height() * 0.55))
    demo = target is None
    w = NaiwaDeleter(target, pos, demo=demo, seed=seed)

    def on_phase(name):
        shot = SHOTS.get(name)
        if shot:
            QTimer.singleShot(shot[1], lambda n=shot[0]: grab(n))
        if name == "ask" and not demo:
            QTimer.singleShot(700, w.accept)

    w.phaseChanged.connect(on_phase)
    w.done.connect(app.quit)
    w.start()
    QTimer.singleShot(16000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
