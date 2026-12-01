"""参考版 `win-x64` 的 12 个专用音效。

每个音效一个 QMediaPlayer，允许脚步、笑声、吃东西的声音按时间轴排队；
少一个文件也不会让整段表演失败，只会静默。
"""
import os

from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer

from .resources import asset, log

SOUND_NAMES = (
    "laugh",
    "question",
    "step",
    "step-other",
    "step-heavy",
    "suck",
    "chew-1",
    "chew-2",
    "chew-3",
    "gulp",
    "burp",
    "encore",
)


class Audio:
    def __init__(self):
        self.enabled = True
        self.players = {}
        self.outputs = {}
        self.missing = set()

    def _player(self, name):
        if not self.enabled:
            return None
        hit = self.players.get(name)
        if hit is not None:
            return hit
        if name in self.missing:
            return None
        path = asset("audio", f"{name}.wav")
        if not os.path.exists(path):
            self.missing.add(name)
            log(f"[audio] missing {path}")
            return None
        try:
            player = QMediaPlayer()
            output = QAudioOutput()
            player.setAudioOutput(output)
            player.setSource(QUrl.fromLocalFile(path))
            output.setVolume(0.86)
            self.players[name] = player
            self.outputs[name] = output
            return player
        except Exception as e:
            self.missing.add(name)
            log(f"[audio] {name} disabled: {e}")
            return None

    def play(self, name):
        player = self._player(name)
        if player is None:
            return
        try:
            player.setPosition(0)
            player.play()
        except Exception as e:
            log(f"[audio] play {name} failed: {e}")

    def play_laugh(self):
        self.play("laugh")

    def stop(self, name=None):
        if name is None:
            for player in self.players.values():
                try:
                    player.stop()
                except Exception:
                    pass
            return
        player = self.players.get(name)
        if player is not None:
            try:
                player.stop()
            except Exception:
                pass
