"""一次性素材整理脚本：从 repo 里取素材，整理成 naiwa-deleter 需要的样子。

运行一次即可：
    python scripts/prepare_assets.py

产出（都在 assets/ 下）：
    naiwa_spritesheet.png      奶蛙精灵图（8 列 x 192x208，来自 codex-pet-naiwa）
    explosion_spritesheet.png 爆炸序列帧（5 列 x 3 行，缩小到原 1/4）
    audio/bgm.mp3             背景音乐
    audio/explosion.mp4       爆炸音效（原项目就是用视频文件当音效）
    icon.ico / icon.icns      用奶蛙待机第一帧做的图标
"""
import os
import sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "repo")
ASSETS = os.path.join(ROOT, "assets")

NAIWA_SRC = os.path.join(REPO, "codex-pet-naiwa", "naifrog", "web-spritesheet.png")
MONSTER_ASSETS = os.path.join(REPO, "MonsterDeleter", "assets")


def make_icons(sheet: Image.Image):
    # 待机第一帧，按 alpha 裁出奶蛙本体，居中放到正方形里
    frame = sheet.crop((0, 0, 192, 208))
    bbox = frame.getchannel("A").getbbox()
    frog = frame.crop(bbox)
    size = max(frog.size)
    pad = int(size * 0.06)
    square = Image.new("RGBA", (size + pad * 2, size + pad * 2), (0, 0, 0, 0))
    square.paste(frog, ((square.width - frog.width) // 2, (square.height - frog.height) // 2), frog)

    square.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "icon.ico"), sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    square.resize((512, 512), Image.LANCZOS).save(os.path.join(ASSETS, "icon.icns"), format="ICNS")
    square.resize((256, 256), Image.LANCZOS).save(os.path.join(ASSETS, "icon.png"))


def main():
    os.makedirs(os.path.join(ASSETS, "audio"), exist_ok=True)

    sheet = Image.open(NAIWA_SRC).convert("RGBA")
    assert sheet.size == (1536, 1872), sheet.size
    sheet.save(os.path.join(ASSETS, "naiwa_spritesheet.png"), optimize=True)
    make_icons(sheet)

    boom = Image.open(os.path.join(MONSTER_ASSETS, "爆炸_spritesheet_transparent.png")).convert("RGBA")
    boom = boom.resize((boom.width // 4, boom.height // 4), Image.LANCZOS)
    boom.save(os.path.join(ASSETS, "explosion_spritesheet.png"), optimize=True)
    print("explosion frames:", boom.size[0] // 5, "x", boom.size[1] // 3)

    for src, dst in (("bgm(1).mp3", "bgm.mp3"), ("爆炸.MP4", "explosion.mp4")):
        with open(os.path.join(MONSTER_ASSETS, "音频", src), "rb") as f, open(os.path.join(ASSETS, "audio", dst), "wb") as g:
            g.write(f.read())
    print("done")


if __name__ == "__main__":
    sys.exit(main())
