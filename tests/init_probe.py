"""开发用：量一下初始化各步骤耗时（精灵图加载、切帧、爆炸帧、音频、控件）。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QPoint  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "init_probe.log")
fh = open(OUT, "w", encoding="utf-8")


def say(msg):
    fh.write(msg + "\n")
    fh.flush()


def main():
    t0 = time.time()
    app = QApplication(sys.argv)
    say(f"QApplication {time.time()-t0:.3f}")
    from naiwa_deleter.animator import SpriteSheet
    from naiwa_deleter.audio import Audio
    from naiwa_deleter.resources import asset

    t = time.time()
    sheet = SpriteSheet(asset("naiwa_spritesheet@2x.png"), cols=8, rows=11)
    say(f"load sheet {time.time()-t:.3f}")
    dpr = 1.25
    t = time.time()
    sheet.frames_for(0, 0, 1, scale=1.25 / 2, dpr=dpr)
    say(f"1 idle frame {time.time()-t:.3f}")
    t = time.time()
    sheet.frames_for(2, 0, 8, scale=1.25 / 2, dpr=dpr)
    say(f"8 run frames {time.time()-t:.3f}")
    t = time.time()
    boom = SpriteSheet(asset("explosion_spritesheet.png"), cols=5, rows=3)
    boom.frames_for(0, 0, 15, scale=0.9, dpr=dpr)
    say(f"boom 15 frames {time.time()-t:.3f}")
    t = time.time()
    Audio()
    say(f"Audio {time.time()-t:.3f}")
    t = time.time()
    from naiwa_deleter.app import NaiwaDeleter
    w = NaiwaDeleter(None, QPoint(700, 420), demo=True)
    say(f"NaiwaDeleter init (warm caches) {time.time()-t:.3f}")
    t = time.time()
    w.start()
    app.processEvents()
    say(f"start+processEvents {time.time()-t:.3f}")
    w.cancel()
    say("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
