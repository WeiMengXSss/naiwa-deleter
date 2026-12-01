"""参考版 `win-x64` 的 12 个专用音效。

参考版使用 `System.Media.SoundPlayer` 一类低延迟播放器；这里用
`QSoundEffect`，并在创建时一次性把所有 WAV 预加载好。这样时间轴到点
再调用 `play()` 时不会临时读文件/建播放器，声音不会比画面晚半拍。
少一个文件也不会让整段表演失败，只会静默。
"""
import os

from PyQt6.QtCore import QUrl
from PyQt6.QtMultimedia import QSoundEffect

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
        self.sounds = {}
        self.missing = set()
        self._load_all()

    def _load_all(self):
        if not self.enabled:
            return
        for name in SOUND_NAMES:
            self._load(name)

    def _load(self, name):
        if name in self.sounds or name in self.missing:
            return
        path = asset("audio", f"{name}.wav")
        if not os.path.exists(path):
            self.missing.add(name)
            log(f"[audio] missing {path}")
            return
        try:
            sound = QSoundEffect()
            sound.setSource(QUrl.fromLocalFile(path))
            sound.setVolume(0.86)
            sound.setLoopCount(1)
            self.sounds[name] = sound
        except Exception as e:
            self.missing.add(name)
            log(f"[audio] {name} disabled: {e}")

    def play(self, name):
        sound = self.sounds.get(name)
        if sound is None:
            return
        try:
            # 同一个音效可能在 0.55s 内连续触发（脚步），先停再播避免排队。
            if sound.isPlaying():
                sound.stop()
            sound.play()
        except Exception as e:
            log(f"[audio] play {name} failed: {e}")

    def play_laugh(self):
        self.play("laugh")

    def stop(self, name=None):
        if name is None:
            for sound in self.sounds.values():
                try:
                    sound.stop()
                except Exception:
                    pass
            return
        sound = self.sounds.get(name)
        if sound is not None:
            try:
                sound.stop()
            except Exception:
                pass
