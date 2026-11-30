"""把 repo/ 里的奶蛙素材整理成 assets/naiwa/ 下的统一帧序列。

素材来源（按重要程度）：
  repo/naiwa-desktop-pet/        走路 walk.nwp、指向姿势 seq.nwp、发蔫 feed.nwp、
                                 原版笑声.wav —— 最主要
  repo/naiwa-pet-v2.5.1/         素材.nwp（426x618 @30fps）里的大笑帧、待机帧、张嘴帧
  repo/NaiJia/角色/奶蛙/定格.png  高分辨率的指向姿势（和 seq.nwp 同一姿势，用来做“歪头问话”）

统一画布 640x618，人物头部中心放在 x=320，脚底放在 y=618，这样所有姿势切换时脚不跳。
“歪头”不是另画一张图，而是把指向姿势绕脚底旋转 8°，对没有脖子的奶蛙来说就是歪头。

用法：
    python scripts/prepare_naiwa_assets.py            # 重新生成
    python scripts/prepare_naiwa_assets.py --preview  # 额外输出 build/naiwa_preview.png 方便肉眼检查
"""
import argparse
import io
import json
import os
import shutil
import struct
import zipfile

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(ROOT, "repo")
OUT = os.path.join(ROOT, "assets", "naiwa")

CANVAS_W, CANVAS_H = 640, 618
HEAD_X = 320
FEET_Y = 618
PET_SCALE = 0.243         # 运行时显示比例，和 naiwa-pet 默认「中」号（150px）对齐
LAUGH_START, LAUGH_END = 25, 160   # 422 帧里挑了笑得最连贯的一段（约 4.5 秒）
TILT_DEG = -8             # 歪头角度（负数是朝左边文件的方向歪，镜像后自动朝右）


def _open_nwp(path):
    return zipfile.ZipFile(path)


def _read_png(z, name):
    return Image.open(io.BytesIO(z.read(name))).convert("RGBA")


def _bbox(im):
    b = im.getbbox()
    if b is None:
        raise ValueError("空图片")
    return b


def _head_center_x(im, top_ratio=0.22, alpha=200):
    """头顶往下 22% 那一带的像素重心，用来把不同姿势的头部对齐。"""
    a = np.asarray(im)[..., 3]
    rows = np.where(a.max(axis=1) > 30)[0]
    top, bottom = rows.min(), rows.max()
    band = a[top:top + max(1, int((bottom - top) * top_ratio))]
    ys, xs = np.where(band > alpha)
    if len(xs) == 0:
        b = _bbox(im)
        return (b[0] + b[2]) / 2
    return float(xs.mean())


def _paste_aligned(im, canvas_w=CANVAS_W, canvas_h=CANVAS_H, head_x=HEAD_X, feet_y=FEET_Y):
    """按头部中心 + 脚底对齐贴到统一画布上。"""
    b = _bbox(im)
    hx = _head_center_x(im)
    x = int(round(head_x - hx))
    y = int(round(feet_y - b[3]))
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    canvas.alpha_composite(im, (x, y))
    return canvas


def _save(im, *parts):
    path = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, optimize=True)
    return path


def _scaled_point_pose():
    """NaiJia 的高清指向姿势，缩放到和走路帧一样高（618px）。"""
    src = Image.open(os.path.join(REPO, "NaiJia", "角色", "奶蛙", "定格.png")).convert("RGBA")
    b = _bbox(src)
    s = CANVAS_H / float(b[3] - b[1])
    im = src.resize((max(1, round(src.width * s)), max(1, round(src.height * s)), ), Image.LANCZOS)
    return im


def _rotated(im, canvas_w, canvas_h, paste_y, angle, pivot):
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    canvas.alpha_composite(im, (0, paste_y))
    return canvas.rotate(angle, resample=Image.BICUBIC, center=pivot, expand=False)


def _hand_tip(im):
    """指向姿势里伸出去那只手的最高/最左点，用来画一条虚线指到文件上。"""
    a = np.asarray(im)[..., 3]
    ys, xs = np.where(a > 200)
    sel = (xs < 300) & (ys < 480)
    x0 = int(xs[sel].min())
    y0 = int(ys[sel][xs[sel] == x0].mean())
    return x0, y0


def _make_icon(point_im):
    """深色圆角底 + 奶蛙，做出在浅色/深色任务栏都看得清的图标。"""
    char = point_im.copy()
    b = _bbox(char)
    char = char.crop(b)
    size = 1024
    pad = 96
    inner = size - pad * 2
    s = min(inner / char.width, inner / char.height)
    char = char.resize((max(1, round(char.width * s)), max(1, round(char.height * s))), Image.LANCZOS)

    bg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    d.rounded_rectangle((8, 8, size - 8, size - 8), radius=200, fill=(28, 30, 36, 255))
    x = (size - char.width) // 2
    y = size - pad - char.height
    bg.alpha_composite(char, (x, y))

    _save(bg.resize((512, 512), Image.LANCZOS), "..", "icon.png")
    _save(bg, "..", "icon_1024.png")

    ico = os.path.join(ROOT, "assets", "icon.ico")
    bg.save(ico, sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

    # macOS：PNG 形式的 .icns（ic07~ic10 + 小尺寸）
    entries = [(b"ic10", 1024), (b"ic09", 512), (b"ic08", 256), (b"ic07", 128),
               (b"icp6", 64), (b"icp5", 32), (b"icp4", 16)]
    chunks = []
    for tag, px in entries:
        buf = io.BytesIO()
        bg.resize((px, px), Image.LANCZOS).save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
        chunks.append(tag + struct.pack(">I", len(data) + 8) + data)
    body = b"".join(chunks)
    icns = b"icns" + struct.pack(">I", len(body) + 8) + body
    with open(os.path.join(ROOT, "assets", "icon.icns"), "wb") as f:
        f.write(icns)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)

    clips = {}

    # ---------- 走路 ----------
    z = _open_nwp(os.path.join(REPO, "naiwa-desktop-pet", "walk.nwp"))
    first = _read_png(z, "walk/0000.png")
    walk_x = int(round(HEAD_X - _head_center_x(first)))
    walk_y = int(round(FEET_Y - _bbox(first)[3]))
    for i in range(8):
        im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        im.alpha_composite(_read_png(z, "walk/%04d.png" % i), (walk_x, walk_y))
        _save(im, "walk", "%04d.png" % i)
    clips["walk"] = {"dir": "walk", "count": 8, "fps": 10, "w": CANVAS_W, "h": CANVAS_H,
                     "ax": HEAD_X, "ay": FEET_Y}

    # ---------- 大笑 / 待机 / 张嘴 ----------
    z = _open_nwp(os.path.join(REPO, "naiwa-pet-v2.5.1", "素材.nwp"))
    first = _read_png(z, "laugh/0000.png")
    laugh_x = int(round(HEAD_X - _head_center_x(first)))
    laugh_y = int(round(FEET_Y - _bbox(first)[3]))
    for i in range(LAUGH_START, LAUGH_END + 1):
        im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        im.alpha_composite(_read_png(z, "laugh/%04d.png" % i), (laugh_x, laugh_y))
        _save(im, "laugh", "%04d.png" % (i - LAUGH_START))
    clips["laugh"] = {"dir": "laugh", "count": LAUGH_END - LAUGH_START + 1, "fps": 30,
                      "w": CANVAS_W, "h": CANVAS_H, "ax": HEAD_X, "ay": FEET_Y}

    for name, src in (("idle", "laugh/0000.png"),):
        im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        im.alpha_composite(_read_png(z, src), (laugh_x, laugh_y))
        _save(im, name, "0000.png")
        clips[name] = {"dir": name, "count": 1, "fps": 1, "w": CANVAS_W, "h": CANVAS_H,
                       "ax": HEAD_X, "ay": FEET_Y}

    # ---------- 发蔫（点「不是」/超时后的反应） ----------
    z = _open_nwp(os.path.join(REPO, "naiwa-desktop-pet", "feed.nwp"))
    feed = _paste_aligned(_read_png(z, "feed/0000.png"))
    _save(feed, "feed", "0000.png")
    clips["feed"] = {"dir": "feed", "count": 1, "fps": 1, "w": CANVAS_W, "h": CANVAS_H,
                     "ax": HEAD_X, "ay": FEET_Y}

    # ---------- 吃：drag.nwp 的“张嘴”段（原版就是拿它做吃文件/悬停张嘴的） ----------
    # drag.nwp 120 帧里，0 是闭嘴，1~19 是张大嘴；19 帧身体开始转，20 帧以后合嘴/转身，30 帧后是转圈，
    # 都不是吃，所以张嘴段只取 0~18（从闭嘴开始，到最大张嘴、身体还没转走）。
    z = _open_nwp(os.path.join(REPO, "naiwa-pet-v2.5.1", "drag.nwp"))
    first = _read_png(z, "drag/0000.png")
    drag_x = int(round(HEAD_X - _head_center_x(first)))
    drag_y = int(round(FEET_Y - _bbox(first)[3]))
    for i in range(19):
        im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        im.alpha_composite(_read_png(z, "drag/%04d.png" % i), (drag_x, drag_y))
        _save(im, "eat_open", "%04d.png" % i)
    clips["eat_open"] = {"dir": "eat_open", "count": 19, "fps": 15, "w": CANVAS_W, "h": CANVAS_H,
                         "ax": HEAD_X, "ay": FEET_Y}

    # 咀嚼：张大嘴 / 闭嘴交替 3 次，做成一个短循环
    chew_src = [18, 0, 18, 0, 18, 0]
    for k, i in enumerate(chew_src):
        im = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
        im.alpha_composite(_read_png(z, "drag/%04d.png" % i), (drag_x, drag_y))
        _save(im, "eat_chew", "%04d.png" % k)
    clips["eat_chew"] = {"dir": "eat_chew", "count": len(chew_src), "fps": 12, "w": CANVAS_W, "h": CANVAS_H,
                         "ax": HEAD_X, "ay": FEET_Y}

    # ---------- 指向 ----------
    point = _paste_aligned(_scaled_point_pose())
    _save(point, "point", "0000.png")
    clips["point"] = {"dir": "point", "count": 1, "fps": 1, "w": CANVAS_W, "h": CANVAS_H,
                      "ax": HEAD_X, "ay": FEET_Y}

    # ---------- 歪头问话（绕脚底旋转，多留 40px 顶部余量） ----------
    ask_h = 700
    ask_pivot = (HEAD_X, 658)
    ask_base = Image.new("RGBA", (CANVAS_W, ask_h), (0, 0, 0, 0))
    ask_base.alpha_composite(point, (0, 40))
    ask = ask_base.rotate(TILT_DEG, resample=Image.BICUBIC, center=ask_pivot, expand=False)
    _save(ask, "ask", "0000.png")
    hand_x, hand_y = _hand_tip(ask)
    clips["ask"] = {"dir": "ask", "count": 1, "fps": 1, "w": CANVAS_W, "h": ask_h,
                    "ax": HEAD_X, "ay": ask_pivot[1], "hand": [hand_x, hand_y]}
    _save(ask_base.rotate(-TILT_DEG, resample=Image.BICUBIC, center=ask_pivot, expand=False),
          "build_check", "ask_neg.png")

    # ---------- 图标 + 声音 ----------
    _make_icon(_scaled_point_pose())
    laugh_wav = os.path.join(REPO, "naiwa-desktop-pet", "原版笑声.wav")
    os.makedirs(os.path.join(ROOT, "assets", "audio"), exist_ok=True)
    shutil.copyfile(laugh_wav, os.path.join(ROOT, "assets", "audio", "naiwa_laugh.wav"))

    manifest = {
        "canvas": [CANVAS_W, CANVAS_H],
        "pet_scale": PET_SCALE,
        "clips": clips,
        "sources": [
            "repo/naiwa-desktop-pet: walk.nwp / seq.nwp / feed.nwp（点「不是」后的发蔫） / 原版笑声.wav",
            "repo/naiwa-pet-v2.5.1: 素材.nwp（laugh 25-160 帧）",
            "repo/naiwa-pet-v2.5.1: drag.nwp 第 0-18 帧（张嘴吃文件；30 帧后是转身，不采用）",
            "repo/NaiJia/角色/奶蛙/定格.png: 高清指向姿势",
        ],
    }
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    if args.preview:
        names = [("walk", 0), ("walk", 4), ("feed", 0), ("idle", 0), ("laugh", 30), ("laugh", 79),
                 ("eat_open", 0), ("eat_open", 9), ("eat_open", 18), ("eat_chew", 0),
                 ("eat_chew", 1), ("point", 0), ("ask", 0)]
        cell_w, cell_h = 220, 300
        rows = (len(names) + 3) // 4
        sheet = Image.new("RGBA", (cell_w * 4, cell_h * rows + 20), (238, 238, 238, 255))
        d = ImageDraw.Draw(sheet)
        for k, (clip, idx) in enumerate(names):
            fp = os.path.join(OUT, clip, "%04d.png" % idx)
            im = Image.open(fp).convert("RGBA")
            im.thumbnail((cell_w - 10, cell_h - 30))
            x, y = (k % 4) * cell_w + 5, (k // 4) * cell_h + 18
            sheet.alpha_composite(im, (x, y))
            d.text((x, y + cell_h - 28), "%s %d" % (clip, idx), fill=(0, 0, 0, 255))
        sheet.save(os.path.join(ROOT, "build", "naiwa_preview.png"))

    total = sum(len(files) for _, _, files in os.walk(OUT))
    print("done:", OUT, "files:", total)


if __name__ == "__main__":
    main()
