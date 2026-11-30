"""把奶蛙精灵图用 AI 超分（EDSR x4）放大，再缩到 2 倍，得到清晰的 @2x 精灵图。

    python scripts/upscale_sprites.py

输入：repo/codex-pet-naiwa/naifrog/spritesheet.webp（1536x2288，11 行 x 8 列，一格 192x208）
输出：assets/naiwa_spritesheet@2x.png（3072x4576，一格 384x416）

依赖：opencv-contrib-python（pip install opencv-contrib-python）和 EDSR_x4.pb 模型。
模型会自动从 GitHub 下载到 build/models/EDSR_x4.pb（约 38 MB）。
透明部分先做预乘再超分，避免边缘出现黑边/绿边。
"""
import os
import sys
import time
import urllib.request

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "repo", "codex-pet-naiwa", "naifrog", "spritesheet.webp")
OUT = os.path.join(ROOT, "assets", "naiwa_spritesheet@2x.png")
MODEL_URL = "https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x4.pb"
MODEL = os.path.join(ROOT, "build", "models", "EDSR_x4.pb")

COLS, CELL_W, CELL_H = 8, 192, 208
OUT_SCALE = 2  # 最终输出倍数（相对原图）


def ensure_model():
    if not os.path.exists(MODEL):
        os.makedirs(os.path.dirname(MODEL), exist_ok=True)
        print("downloading EDSR_x4.pb ...")
        urllib.request.urlretrieve(MODEL_URL, MODEL)
    return MODEL


def upscale_row(row_rgba: np.ndarray, sr: "cv2.dnn_superres.DnnSuperResImpl") -> np.ndarray:
    a = row_rgba[:, :, 3].astype(np.float32) / 255.0
    premul = row_rgba[:, :, :3].astype(np.float32) * a[:, :, None]

    h, w = premul.shape[:2]
    big = sr.upsample(premul[:, :, ::-1].astype(np.uint8))[:, :, ::-1].astype(np.float32)  # x4, BGR<->RGB

    alpha = cv2.resize(row_rgba[:, :, 3], (w * 4, h * 4), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255.0
    a4 = np.clip(alpha, 0, 1)[:, :, None]
    rgb = np.where(a4 > 1e-4, big / np.maximum(a4, 1e-4), 0)

    out = np.concatenate([np.clip(rgb, 0, 255), alpha[:, :, None] * 255], axis=2)
    if OUT_SCALE != 4:
        out = cv2.resize(out, (w * OUT_SCALE, h * OUT_SCALE), interpolation=cv2.INTER_AREA)
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ensure_model()
    sr = cv2.dnn_superres.DnnSuperResImpl_create()
    sr.readModel(MODEL)
    sr.setModel("edsr", 4)

    src = Image.open(SRC).convert("RGBA")
    rows = src.height // CELL_H
    sheet = np.array(src)
    out_rows = []
    for r in range(rows):
        t = time.time()
        row = sheet[r * CELL_H:(r + 1) * CELL_H]
        out_rows.append(upscale_row(row, sr))
        print(f"row {r} done in {time.time() - t:.1f}s")
    result = np.concatenate(out_rows, axis=0)
    Image.fromarray(result, "RGBA").save(OUT, optimize=True)
    print("saved", OUT, result.shape[1], "x", result.shape[0])


if __name__ == "__main__":
    sys.exit(main())
