"""开发用：测各个播放器第一次 play() 到底花了多久（写进 build/audio_probe.log）。"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from naiwa_deleter.audio import Audio  # noqa: E402

LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "audio_probe.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
fh = open(LOG, "w", encoding="utf-8")


def say(msg):
    fh.write(f"{msg}\n")
    fh.flush()


def main():
    app = QApplication(sys.argv)
    t = time.time()
    a = Audio()
    say(f"init {time.time() - t:.3f}")
    steps = iter((("bgm", a.play_bgm), ("bgm2", a.play_bgm), ("laugh", a.play_laugh), ("boom", a.play_explosion)))

    def step():
        try:
            name, fn = next(steps)
        except StopIteration:
            say("done")
            app.quit()
            return
        t = time.time()
        fn()
        say(f"{name} {time.time() - t:.3f}")
        QTimer.singleShot(1200, step)

    QTimer.singleShot(0, step)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
