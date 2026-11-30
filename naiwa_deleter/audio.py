"""奶蛙笑声。

固定使用 `repo/naiwa-desktop-pet/原版笑声.wav`（原版 C# `Assets.AudioPath` 指向的同一份）；
NaiJia/Naiwa 的 622k 版本是另一条录音，开头多约 0.4 秒空白、整体更轻，本流程不使用。
素材缺失时静默跳过，不影响流程。
"""
import os

from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

from .resources import asset, log


class Audio:
    def __init__(self):
        self.enabled = True
        self.player = None
        try:
            path = asset("audio", "naiwa_laugh.wav")
            if not os.path.exists(path):
                raise FileNotFoundError(path)
            self.player = QMediaPlayer()
            self.output = QAudioOutput()
            self.player.setAudioOutput(self.output)
            self.player.setSource(QUrl.fromLocalFile(path))
            self.output.setVolume(0.9)
        except Exception as e:   # 没有音频后端也能跑
            log(f"[audio] disabled: {e}")
            self.enabled = False

    def play_laugh(self):
        if self.enabled and self.player is not None:
            self.player.setPosition(0)
            self.player.play()

    def stop(self):
        if self.enabled and self.player is not None:
            self.player.stop()
