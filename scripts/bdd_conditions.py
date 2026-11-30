"""Lấy điều kiện thời điểm và thời tiết cho từng video BDD100K MOT (tập val).

Script không tải cả tệp zip. Nó đọc mục lục qua HTTP Range rồi chỉ tải
các tệp JSON nhãn của những video có trong images20-track-val-1.zip.

Chạy:  python scripts/bdd_conditions.py
Kết quả: data/raw/video_conditions.csv
"""
import csv
import json
import sys
from pathlib import Path

from remotezip import RemoteZip

BASE = "http://128.32.162.150/bdd100k/"
TRACK_ZIP = BASE + "mot20/images20-track-val-1.zip"
LABEL_ZIP = BASE + "bdd100k_labels.zip"
OUT = Path("data/raw/video_conditions.csv")

# Quy đổi theo HOP_DONG_NHOM.md mục 4. Giá trị khác trả về None, tức ô unknown.
TIME_MAP = {"daytime": "ngay", "night": "dem", "dawn/dusk": "chang_vang"}
WEATHER_MAP = {"clear": "quang", "rainy": "mua", "foggy": "suong"}


def to_cell(timeofday, weather):
    t = TIME_MAP.get(timeofday)
    w = WEATHER_MAP.get(weather)
    return f"{t}_{w}" if t and w else "unknown"


def main():
    with RemoteZip(TRACK_ZIP) as z:
        frames = {}
        for info in z.infolist():
            if info.is_dir():
                continue
            video = info.filename.split("/")[-2]
            frames[video] = frames.get(video, 0) + 1

    rows = []
    with RemoteZip(LABEL_ZIP) as z:
        index = {
            f.rsplit("/", 1)[1].rsplit(".", 1)[0]: f
            for f in (i.filename for i in z.infolist() if not i.is_dir())
        }
        for n, video in enumerate(sorted(frames), 1):
            path = index.get(video)
            attrs = json.loads(z.read(path)).get("attributes", {}) if path else {}
            tod = attrs.get("timeofday", "missing")
            wea = attrs.get("weather", "missing")
            rows.append({
                "video_id": video,
                "n_frames": frames[video],
                "timeofday": tod,
                "weather": wea,
                "scene": attrs.get("scene", "missing"),
                "cell_id": to_cell(tod, wea),
                "label_file": path or "",
            })
            print(f"\r{n}/{len(frames)}", end="", file=sys.stderr)
    print(file=sys.stderr)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} videos to {OUT}")


if __name__ == "__main__":
    main()
