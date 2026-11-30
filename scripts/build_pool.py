"""Chọn video, tải khung hình và sinh data_manifest.csv cùng observations.csv.

Chạy sau scripts/bdd_conditions.py:
    python scripts/build_pool.py

Đầu vào:  data/raw/video_conditions.csv
Đầu ra:   data/pool/<video_id>/<frame 4 chữ số>.jpg   (không push, xem .gitignore)
          data_manifest.csv
          evidence/observations.csv
          evidence/selected_videos.csv   (video nào được chọn cho ô nào, vì sao)
"""
import csv
import hashlib
import random
from datetime import date
from pathlib import Path

from remotezip import RemoteZip

SEED = 16
BASE = "http://128.32.162.150/bdd100k/"
TRACK_ZIP = BASE + "mot20/images20-track-val-1.zip"
LICENSE_URL = BASE + "LICENSE.txt"
ZIP_PREFIX = "bdd100k/images/track/val"
CHECKED_BY = "Dang Thu Huong"
TODAY = date.today().isoformat()

# Ô -> (số video, số khung liên tiếp mỗi video).
# Thiết kế có chủ đích: vài ô nhiều ảnh nhưng ít cảnh, để đếm ảnh đánh lừa đếm cảnh.
PLAN = {
    "ngay_quang": (5, 12),
    "dem_quang": (5, 12),
    "chang_vang_quang": (3, 12),
    "ngay_mua": (2, 20),
    "dem_mua": (1, 40),
    "chang_vang_mua": (1, 12),
    "unknown": (3, 10),
}

MANIFEST_COLS = [
    "sample_id", "source_name", "source_url", "source_version", "source_item_id",
    "access_date", "license_ref", "rights_status", "approved_use", "rights_checked_on",
    "rights_checked_by", "share_allowed", "transformations", "checksum", "role", "group_id",
]


def pick_videos(conditions):
    rng = random.Random(SEED)
    chosen = []
    for cell, (n_videos, n_frames) in PLAN.items():
        pool = sorted(r["video_id"] for r in conditions if r["cell_id"] == cell)
        if len(pool) < n_videos:
            raise SystemExit(f"Ô {cell} chỉ có {len(pool)} video, cần {n_videos}")
        for video in rng.sample(pool, n_videos):
            chosen.append((cell, video, n_frames))
    return chosen


def main():
    conditions = list(csv.DictReader(open("data/raw/video_conditions.csv", encoding="utf-8")))
    by_video = {r["video_id"]: r for r in conditions}
    chosen = pick_videos(conditions)

    # Video có nhãn BDD mâu thuẫn với kiểm bằng mắt (visual_ok=false) -> cell_id=unknown.
    # Lý do: điều kiện thật chưa biết. Không tự gán lại nhãn để khỏi trộn nhãn nhóm vào nhãn gốc.
    disputed = set()
    check_path = Path("evidence/label_check.csv")
    if check_path.exists():
        disputed = {
            r["video_id"] for r in csv.DictReader(open(check_path, encoding="utf-8"))
            if r["visual_ok"].strip().lower() == "false"
        }

    manifest, observations, selected = [], [], []
    with RemoteZip(TRACK_ZIP) as z:
        names = {i.filename for i in z.infolist() if not i.is_dir()}
        for cell, video, n_frames in chosen:
            final_cell = "unknown" if video in disputed else cell
            total = int(by_video[video]["n_frames"])
            start = (total - n_frames) // 2 + 1  # lấy đoạn giữa video, khung đánh số từ 1
            out_dir = Path("data/pool") / video
            out_dir.mkdir(parents=True, exist_ok=True)
            for frame in range(start, start + n_frames):
                src = f"{ZIP_PREFIX}/{video}/{video}-{frame:07d}.jpg"
                if src not in names:
                    raise SystemExit(f"Không thấy {src} trong zip")
                dst = out_dir / f"{frame:04d}.jpg"
                if not dst.exists():
                    dst.write_bytes(z.read(src))
                sample_id = f"img-{video}-{frame:04d}"
                manifest.append({
                    "sample_id": sample_id,
                    "source_name": "BDD100K",
                    "source_url": TRACK_ZIP,
                    "source_version": "MOT 2020 val (images20-track-val-1)",
                    "source_item_id": src,
                    "access_date": TODAY,
                    "license_ref": LICENSE_URL,
                    "rights_status": "allowed",
                    "approved_use": "lab",
                    "rights_checked_on": TODAY,
                    "rights_checked_by": CHECKED_BY,
                    "share_allowed": "no",
                    "transformations": "none",
                    "checksum": "sha256:" + hashlib.sha256(dst.read_bytes()).hexdigest(),
                    "role": "pool",
                    "group_id": video,
                })
                observations.append({"sample_id": sample_id, "cell_id": final_cell, "scene_id": video})
            print(f"{final_cell:18} {video}  frames {start}-{start + n_frames - 1}")
            info = by_video[video]
            selected.append({
                "video_id": video, "cell_id": cell, "final_cell_id": final_cell,
                "timeofday": info["timeofday"],
                "weather": info["weather"], "first_frame": start, "n_frames": n_frames,
                "seed": SEED,
            })

    def write(path, rows, cols):
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)

    write("data_manifest.csv", manifest, MANIFEST_COLS)
    write("evidence/observations.csv", observations, ["sample_id", "cell_id", "scene_id"])
    write("evidence/selected_videos.csv", selected, list(selected[0]))
    print(f"{len(manifest)} ảnh, {len(selected)} video")


if __name__ == "__main__":
    main()
