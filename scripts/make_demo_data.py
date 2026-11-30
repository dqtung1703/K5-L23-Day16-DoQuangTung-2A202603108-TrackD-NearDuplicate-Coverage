"""Tạo dữ liệu GIẢ để chạy thử phash_group.py trước khi có dữ liệu thật (Mốc 1).

Ảnh là nhiễu mịn được dịch dần theo khung (giả lập xe chạy). Video đêm bị làm tối
để thấy hiện tượng pHash gộp nhầm ảnh tối. KHÔNG dùng số liệu từ dữ liệu này để nộp bài.

  python scripts/make_demo_data.py
  python scripts/phash_group.py --pool data/demo/pool --obs data/demo/observations.csv \
      --manifest data/demo/data_manifest.csv --out data/demo/out --review-dir data/demo/review
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageFilter

CELLS = ["ngay_quang", "ngay_mua", "dem_quang", "dem_mua", "chang_vang_quang"]


def make_video(rng, n_frames, dark, step, size=(320, 180)):
    w, h = size
    base = rng.random((h // 6, (w + step * n_frames) // 6 + 2)) * 255
    big = Image.fromarray(base.astype(np.uint8)).resize(
        (base.shape[1] * 6, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))
    frames = []
    for f in range(n_frames):
        crop = np.asarray(big.crop((f * step, 0, f * step + w, h)), dtype=float)
        if dark:
            crop = crop * 0.12 + rng.normal(0, 2, crop.shape)
        frames.append(Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).convert("RGB"))
    return frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("data/demo"))
    ap.add_argument("--seed", type=int, default=16)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    obs, man = [], []
    for v in range(14):
        video_id = f"demo{v:04d}"
        cell = CELLS[v % len(CELLS)]
        frames = make_video(rng, n_frames=int(rng.integers(6, 15)), dark=cell.startswith("dem"),
                            step=int(rng.integers(4, 14)))
        d = args.out / "pool" / video_id
        d.mkdir(parents=True, exist_ok=True)
        for f, im in enumerate(frames):
            im.save(d / f"{f * 5:04d}.jpg", quality=92)
            sid = f"img-{video_id}-{f * 5:04d}"
            obs.append({"sample_id": sid, "cell_id": cell, "scene_id": video_id})
            man.append({"sample_id": sid, "role": "dev" if v < 4 else "pool", "group_id": video_id})
    pd.DataFrame(obs).to_csv(args.out / "observations.csv", index=False)
    pd.DataFrame(man).to_csv(args.out / "data_manifest.csv", index=False)
    print(f"Đã tạo {len(obs)} ảnh giả từ 14 video vào {args.out}/")


if __name__ == "__main__":
    main()
