"""Tạo trang HTML xem ảnh giữa của mỗi video cạnh nhãn BDD, và tệp CSV để ghi kết quả kiểm bằng mắt.

Chạy:  python scripts/label_check_sheet.py
Mở:    data/label_check.html  (ảnh nằm trong data/, không push)
Điền:  evidence/label_check.csv, cột visual_ok (true/false) và note
"""
import csv
from pathlib import Path

rows = list(csv.DictReader(open("evidence/selected_videos.csv", encoding="utf-8")))
cards, check = [], []
for r in rows:
    mid = int(r["first_frame"]) + int(r["n_frames"]) // 2
    img = f"pool/{r['video_id']}/{mid:04d}.jpg"
    cards.append(
        f"<figure><img src='{img}' loading='lazy'><figcaption><b>{r['cell_id']}</b><br>"
        f"timeofday={r['timeofday']} · weather={r['weather']}<br><code>{r['video_id']}</code>"
        f"</figcaption></figure>"
    )
    check.append({"video_id": r["video_id"], "cell_id": r["cell_id"], "timeofday": r["timeofday"],
                  "weather": r["weather"], "checked_frame": f"img-{r['video_id']}-{mid:04d}",
                  "visual_ok": "", "note": ""})

html = ("<!doctype html><meta charset='utf-8'><title>Kiểm nhãn</title><style>"
        "body{font:14px sans-serif;margin:16px;display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:12px}"
        "img{width:100%}figure{margin:0;border:1px solid #ccc;padding:6px}</style>" + "".join(cards))
Path("data/label_check.html").write_text(html, encoding="utf-8")

out = Path("evidence/label_check.csv")
if out.exists():
    print(f"{out} đã có, không ghi đè")
else:
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(check[0]))
        w.writeheader()
        w.writerows(check)
    print(f"Wrote {out}")
print("Mở data/label_check.html")
