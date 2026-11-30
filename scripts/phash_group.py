"""Đề D · Người 2 · Gộp ảnh gần trùng bằng pHash.

Quy ước (xem HOP_DONG_NHOM.md):
  ảnh   : data/pool/<video_id>/<frame>.jpg
  mã ảnh: img-<video_id>-<frame 4 chữ số>

Nguyên tắc chống rò nhãn:
  - Bước GỘP chỉ dùng ảnh (pHash). Không đọc scene_id, không dùng tên thư mục.
  - scene_id (từ observations.csv) chỉ dùng SAU KHI gộp: để chấm điểm (quét ngưỡng)
    và để chọn cặp cho người kiểm bằng mắt.

Định nghĩa grouped: hai ảnh nằm CÙNG CỤM (thành phần liên thông của đồ thị
"Hamming <= threshold"). Vì gộp nối chuỗi, một cặp cùng cụm có thể có Hamming > threshold.

Đầu ra (mặc định vào evidence/):
  clusters.csv          sample_id, phash, cluster_id, threshold
  pairs.csv             đúng 5 cột của mẫu; near_duplicate để trống cho Người 3
  pairs_detail.csv      thông tin thêm cho từng cặp (nhóm ①-⑤, Hamming, cùng video...)
  threshold_sweep.csv   số cụm, gộp nhầm, tách nhầm theo từng ngưỡng, tách dev/pool và ngày/đêm
  clusters_per_cell.csv số ảnh và số cụm (ước lượng) theo ô
và ảnh ghép từng cặp vào data/review/ (không commit vì share_allowed=no).

Ví dụ:
  # 1) Quét ngưỡng, xem dòng subset=dev trong threshold_sweep.csv để chốt τ
  python scripts/phash_group.py --threshold 8
  # 2) Chốt τ rồi chạy lại với τ đó (không chỉnh thêm sau khi xem kết quả pool)
  python scripts/phash_group.py --threshold 10
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import imagehash
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

UNKNOWN = "unknown"
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
PAIRS_COLUMNS = ["left_id", "right_id", "grouped", "near_duplicate", "reference"]
STRATA_ORDER = [
    ("2_gop_khac_video", "Máy gộp nhưng khác video (nghi gộp nhầm)"),
    ("3_tach_cung_video", "Cùng video nhưng máy không gộp (nghi tách nhầm)"),
    ("5_sat_nguong", "Hamming sát ngưỡng"),
    ("1_gop_cung_video", "Máy gộp, cùng video"),
    ("4_khong_gop_khac_video", "Không gộp, khác video"),
]


# ---------------------------------------------------------------- đọc dữ liệu
def sample_id_from_path(p: Path) -> str:
    video_id = p.parent.name.lower()
    frame = p.stem
    if frame.isdigit():
        frame = frame.zfill(4)
    return f"img-{video_id}-{frame}"


def list_images(pool_dir: Path) -> pd.DataFrame:
    paths = sorted(p for p in pool_dir.glob("*/*") if p.suffix.lower() in IMAGE_EXTS)
    df = pd.DataFrame({"path": paths})
    df["sample_id"] = [sample_id_from_path(p) for p in paths]
    dup = df[df.sample_id.duplicated(keep=False)]
    if not dup.empty:
        sys.exit(f"Trùng sample_id, kiểm tra tên tệp:\n{dup.to_string()}")
    return df


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def time_slice(cell_id: str) -> str:
    for prefix in ("chang_vang", "ngay", "dem"):
        if cell_id.startswith(prefix):
            return prefix
    return UNKNOWN


def attach_metadata(imgs: pd.DataFrame, obs: pd.DataFrame, manifest: pd.DataFrame) -> pd.DataFrame:
    df = imgs.copy()
    if obs.empty:
        print("[cảnh báo] Chưa có observations.csv: không chấm điểm được, scene_id = unknown.")
        df["scene_id"], df["cell_id"] = UNKNOWN, UNKNOWN
    else:
        # Một ảnh có thể ở nhiều ô: scene lấy 1 giá trị, ô lấy ô đầu tiên (chỉ dùng cho lát ngày/đêm).
        first = obs.drop_duplicates("sample_id").set_index("sample_id")
        df["scene_id"] = df.sample_id.map(first["scene_id"]).replace("", UNKNOWN).fillna(UNKNOWN)
        df["cell_id"] = df.sample_id.map(first["cell_id"]).replace("", UNKNOWN).fillna(UNKNOWN)
        missing = (~df.sample_id.isin(first.index)).sum()
        if missing:
            print(f"[cảnh báo] {missing} ảnh không có trong observations.csv (coi là unknown).")
        orphan = set(first.index) - set(df.sample_id)
        if orphan:
            print(f"[cảnh báo] {len(orphan)} sample_id trong observations.csv không tìm thấy ảnh, "
                  f"ví dụ: {sorted(orphan)[:3]}")
    if manifest.empty or "role" not in manifest:
        df["role"] = "pool"
    else:
        df["role"] = df.sample_id.map(manifest.set_index("sample_id")["role"]).fillna("pool")
    excluded = (df.role == "excluded").sum()
    if excluded:
        print(f"[thông tin] Bỏ {excluded} ảnh role=excluded.")
    df = df[df.role != "excluded"].reset_index(drop=True)
    df["time_slice"] = df.cell_id.map(time_slice)
    return df


# ---------------------------------------------------------------- pHash và gộp
def compute_hashes(df: pd.DataFrame, hash_size: int) -> np.ndarray:
    if hash_size * hash_size > 64:
        sys.exit("hash_size tối đa 8 (64 bit) để lưu được trong uint64.")
    hashes = []
    for p in df.path:
        with Image.open(p) as im:
            hashes.append(imagehash.phash(im, hash_size=hash_size))
    df["phash"] = [str(h) for h in hashes]
    return np.array([int(str(h), 16) for h in hashes], dtype=np.uint64)


def hamming_matrix(h: np.ndarray) -> np.ndarray:
    return np.bitwise_count(h[:, None] ^ h[None, :]).astype(np.int16)


def cluster(dist: np.ndarray, threshold: int, allowed: np.ndarray | None) -> np.ndarray:
    """Thành phần liên thông của đồ thị Hamming <= threshold (union-find)."""
    n = len(dist)
    parent = np.arange(n)

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    edges = np.triu(dist <= threshold, k=1)
    if allowed is not None:
        edges &= allowed
    for i, j in zip(*np.nonzero(edges)):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[max(ri, rj)] = min(ri, rj)
    roots = np.array([find(i) for i in range(n)])
    _, labels = np.unique(roots, return_inverse=True)
    return labels


def same_cell_mask(df: pd.DataFrame, obs: pd.DataFrame) -> np.ndarray:
    cells = obs.groupby("sample_id")["cell_id"].apply(set).to_dict() if not obs.empty else {}
    sets = [cells.get(s, {UNKNOWN}) for s in df.sample_id]
    n = len(sets)
    m = np.zeros((n, n), dtype=bool)
    for i in range(n):
        for j in range(i + 1, n):
            m[i, j] = m[j, i] = bool(sets[i] & sets[j])
    return m


# ---------------------------------------------------------------- chấm điểm theo ngưỡng
def pair_scores(labels: np.ndarray, scenes: np.ndarray, idx: np.ndarray) -> dict:
    """So cặp 'cùng cụm' với cặp 'cùng video' trên các ảnh có scene đã biết."""
    known = idx[scenes[idx] != UNKNOWN]
    if len(known) < 2:
        return {}
    lab, sc = labels[known], scenes[known]
    iu = np.triu_indices(len(known), k=1)
    grouped = (lab[:, None] == lab[None, :])[iu]
    same = (sc[:, None] == sc[None, :])[iu]
    tp = int((grouped & same).sum())
    fp = int((grouped & ~same).sum())  # gộp nhầm
    fn = int((~grouped & same).sum())  # tách nhầm
    return {
        "n_images": len(known),
        "n_scenes_verified": len(set(sc)),
        "n_clusters_estimate": len(set(lab)),
        "pairs_same_video": tp + fn,
        "pairs_grouped": tp + fp,
        "gop_dung": tp,
        "gop_nham": fp,
        "tach_nham": fn,
        "precision": f"{tp}/{tp + fp}" if tp + fp else "0/0",
        "recall": f"{tp}/{tp + fn}" if tp + fn else "0/0",
    }


def sweep(df, dist, thresholds, allowed) -> pd.DataFrame:
    scenes = df.scene_id.to_numpy()
    rows = []
    subsets = {"all": np.arange(len(df))}
    for role in ("dev", "pool"):
        if (df.role == role).any():
            subsets[role] = np.flatnonzero(df.role == role)
    for t in thresholds:
        labels = cluster(dist, t, allowed)
        for name, idx in subsets.items():
            for ts in ["all", "ngay", "dem", "chang_vang"]:
                sub = idx if ts == "all" else idx[df.time_slice.to_numpy()[idx] == ts]
                s = pair_scores(labels, scenes, sub)
                if s:
                    rows.append({"threshold": t, "subset": name, "time_slice": ts, **s})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- chọn cặp cho người kiểm
def sample_pairs(df, dist, labels, threshold, quotas, seed, max_per_image, near_band):
    rng = np.random.default_rng(seed)
    idx = np.flatnonzero(df.role.to_numpy() != "dev")  # dev chỉ dùng để chọn ngưỡng
    if len(idx) < 2:
        idx = np.arange(len(df))
    scenes = df.scene_id.to_numpy()
    i, j = np.triu_indices(len(idx), k=1)
    a, b = idx[i], idx[j]
    d = dist[a, b]
    grouped = labels[a] == labels[b]
    known = (scenes[a] != UNKNOWN) & (scenes[b] != UNKNOWN)
    same = known & (scenes[a] == scenes[b])
    masks = {
        "2_gop_khac_video": grouped & known & ~same,
        "3_tach_cung_video": ~grouped & same,
        "5_sat_nguong": np.abs(d.astype(int) - threshold) <= near_band,
        "1_gop_cung_video": grouped & same,
        "4_khong_gop_khac_video": ~grouped & known & ~same,
    }
    used_pairs, uses, rows, notes = set(), {}, [], []
    for key, _ in STRATA_ORDER:
        cand = np.flatnonzero(masks[key])
        rng.shuffle(cand)
        picked = 0
        for k in cand:
            if picked >= quotas[key]:
                break
            pa, pb = int(a[k]), int(b[k])
            if (pa, pb) in used_pairs or uses.get(pa, 0) >= max_per_image or uses.get(pb, 0) >= max_per_image:
                continue
            used_pairs.add((pa, pb))
            uses[pa], uses[pb] = uses.get(pa, 0) + 1, uses.get(pb, 0) + 1
            picked += 1
            rows.append({
                "left_id": df.sample_id[pa], "right_id": df.sample_id[pb],
                "stratum": key, "hamming": int(d[k]),
                "grouped": "true" if grouped[k] else "false",
                "same_video": ("true" if same[k] else "false") if known[k] else UNKNOWN,
                "left_cell": df.cell_id[pa], "right_cell": df.cell_id[pb],
                "_a": pa, "_b": pb,
            })
        notes.append(f"  {key:<24} có {len(cand):>6} cặp ứng viên, chọn {picked}/{quotas[key]}")
    for r in rows:
        r["threshold_used"] = threshold
    return pd.DataFrame(rows), notes


def sample_illustrative_merges(df, dist, labels_ill, t_ill, n, seed, exclude: set):
    """Cặp minh họa: cùng cụm ở ngưỡng t_ill nhưng khác video (ứng viên gộp nhầm).

    Dùng khi ngưỡng chính thức không sinh ra ca gộp nhầm nào. Trong pairs.csv các cặp
    này có grouped=true THEO NGƯỠNG t_ill; cột threshold_used trong pairs_detail.csv ghi rõ.
    """
    rng = np.random.default_rng(seed + 1)
    idx = np.flatnonzero(df.role.to_numpy() != "dev")
    scenes = df.scene_id.to_numpy(dtype=object)
    i, j = np.triu_indices(len(idx), k=1)
    a, b = idx[i], idx[j]
    known = (scenes[a] != UNKNOWN) & (scenes[b] != UNKNOWN)
    cand = np.flatnonzero((labels_ill[a] == labels_ill[b]) & known & (scenes[a] != scenes[b]))
    rng.shuffle(cand)
    rows, uses = [], {}
    for k in cand:
        if len(rows) >= n:
            break
        pa, pb = int(a[k]), int(b[k])
        # tránh lặp ảnh và lặp cặp video để các ví dụ đa dạng
        vpair = tuple(sorted((scenes[pa], scenes[pb])))
        if (pa, pb) in exclude or uses.get(pa) or uses.get(pb) or vpair in uses:
            continue
        uses[pa] = uses[pb] = uses[vpair] = True
        rows.append({
            "left_id": df.sample_id[pa], "right_id": df.sample_id[pb],
            "stratum": f"6_minh_hoa_gop_nham_t{t_ill}", "hamming": int(dist[pa, pb]),
            "grouped": "true", "same_video": "false",
            "left_cell": df.cell_id[pa], "right_cell": df.cell_id[pb],
            "threshold_used": t_ill, "_a": pa, "_b": pb,
        })
    note = f"  {'6_minh_hoa_gop_nham_t' + str(t_ill):<24} có {len(cand):>6} cặp ứng viên, chọn {len(rows)}/{n}"
    return pd.DataFrame(rows), note


def save_review_image(df, row, out: Path, size: int = 320):
    tiles = []
    for k in ("_a", "_b"):
        with Image.open(df.path[row[k]]) as im:
            im = im.convert("RGB")
            im.thumbnail((size, size))
            tiles.append(im.copy())
    h = max(t.height for t in tiles) + 40
    canvas = Image.new("RGB", (size * 2 + 10, h), "white")
    draw = ImageDraw.Draw(canvas)
    for n, t in enumerate(tiles):
        canvas.paste(t, (n * (size + 10), 0))
    draw.text((4, h - 36), f"{row['left_id']}  |  {row['right_id']}", fill="black")
    draw.text((4, h - 20), f"{row['stratum']}  hamming={row['hamming']}  grouped={row['grouped']}", fill="black")
    canvas.save(out, quality=90)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pool", type=Path, default=Path("data/pool"))
    ap.add_argument("--obs", type=Path, default=Path("evidence/observations.csv"))
    ap.add_argument("--manifest", type=Path, default=Path("data_manifest.csv"))
    ap.add_argument("--quota", type=Path, default=Path("evidence/quota.csv"))
    ap.add_argument("--out", type=Path, default=Path("evidence"))
    ap.add_argument("--review-dir", type=Path, default=Path("data/review"))
    ap.add_argument("--threshold", type=int, default=8, help="τ chính thức (Hamming <= τ thì nối)")
    ap.add_argument("--sweep", default="2,4,6,8,10,12,14,16")
    ap.add_argument("--hash-size", type=int, default=8)
    ap.add_argument("--within-cell", action="store_true",
                    help="Chỉ nối hai ảnh có chung ô (nhanh hơn nhưng không thấy gộp nhầm khác ô)")
    ap.add_argument("--seed", type=int, default=16)
    ap.add_argument("--max-per-image", type=int, default=3)
    ap.add_argument("--near-band", type=int, default=2)
    ap.add_argument("--n-pairs", default="12,10,8,6,4",
                    help="Số cặp cho nhóm ②,③,⑤,①,④ theo thứ tự")
    ap.add_argument("--illustrate-threshold", type=int, default=None,
                    help="Thêm cặp minh họa gộp nhầm lấy ở ngưỡng này (ví dụ 14)")
    ap.add_argument("--n-illustrate", type=int, default=6)
    ap.add_argument("--reference", default="README.md#phan-tich-loi-va-buoc-tiep-theo")
    ap.add_argument("--force", action="store_true",
                    help="Cho phép ghi đè pairs.csv khi Người 3 đã điền near_duplicate")
    args = ap.parse_args()

    out_pairs = args.out / "pairs.csv"
    old = read_csv(out_pairs)
    if not old.empty and (old.get("near_duplicate", pd.Series(dtype=str)) != "").any() and not args.force:
        sys.exit(f"{out_pairs} đã có cột near_duplicate được điền. Dùng --force nếu thật sự muốn ghi đè.")

    imgs = list_images(args.pool)
    if len(imgs) < 2:
        sys.exit(f"Không đủ ảnh trong {args.pool} (cần dạng <video_id>/<frame>.jpg).")
    obs, manifest, quota = read_csv(args.obs), read_csv(args.manifest), read_csv(args.quota)
    df = attach_metadata(imgs, obs, manifest)
    print(f"[thông tin] {len(df)} ảnh, role: {df.role.value_counts().to_dict()}")
    if not (df.role == "dev").any():
        print("[cảnh báo] Chưa có ảnh role=dev: ngưỡng chọn trên toàn bộ dữ liệu là tự chấm bài, "
              "chỉ nên dùng để chạy thử.")

    h = compute_hashes(df, args.hash_size)
    dist = hamming_matrix(h)
    allowed = same_cell_mask(df, obs) if args.within_cell else None

    thresholds = sorted({int(x) for x in args.sweep.split(",")} | {args.threshold})
    sw = sweep(df, dist, thresholds, allowed)
    args.out.mkdir(parents=True, exist_ok=True)
    sw.to_csv(args.out / "threshold_sweep.csv", index=False, encoding="utf-8")

    labels = cluster(dist, args.threshold, allowed)
    df["cluster_id"] = [f"c{l:04d}" for l in labels]
    df["threshold"] = args.threshold
    df[["sample_id", "phash", "cluster_id", "threshold"]].to_csv(
        args.out / "clusters.csv", index=False, encoding="utf-8")

    # Số cụm theo ô (ước lượng), giữ cả ô 0 ảnh trong quota
    per_cell = pd.DataFrame(columns=["cell_id", "n_images", "n_clusters_estimate"])
    if not obs.empty:
        m = obs.merge(df[["sample_id", "cluster_id"]], on="sample_id", how="inner")
        per_cell = (m.groupby("cell_id")
                    .agg(n_images=("sample_id", "nunique"), n_clusters_estimate=("cluster_id", "nunique"))
                    .reset_index())
    if not quota.empty:
        per_cell = quota[["cell_id"]].merge(per_cell, on="cell_id", how="outer")
    per_cell = per_cell.fillna(0)
    per_cell[["n_images", "n_clusters_estimate"]] = per_cell[["n_images", "n_clusters_estimate"]].astype(int)
    per_cell["threshold"] = args.threshold
    per_cell.to_csv(args.out / "clusters_per_cell.csv", index=False, encoding="utf-8")

    keys = [k for k, _ in STRATA_ORDER]
    quotas = dict(zip(["2_gop_khac_video", "3_tach_cung_video", "5_sat_nguong",
                       "1_gop_cung_video", "4_khong_gop_khac_video"],
                      [int(x) for x in args.n_pairs.split(",")]))
    pairs, notes = sample_pairs(df, dist, labels, args.threshold, quotas,
                                args.seed, args.max_per_image, args.near_band)
    if args.illustrate_threshold is not None and args.n_illustrate > 0:
        labels_ill = cluster(dist, args.illustrate_threshold, allowed)
        exclude = set(zip(pairs.get("_a", []), pairs.get("_b", [])))
        ill, note = sample_illustrative_merges(df, dist, labels_ill, args.illustrate_threshold,
                                               args.n_illustrate, args.seed, exclude)
        pairs = pd.concat([pairs, ill], ignore_index=True)
        notes.append(note)
    args.review_dir.mkdir(parents=True, exist_ok=True)
    for old_img in args.review_dir.glob("pair_*.jpg"):
        old_img.unlink()
    review_paths = []
    for n, row in enumerate(pairs.to_dict("records"), start=1):
        p = args.review_dir / f"pair_{n:03d}_{row['stratum']}.jpg"
        save_review_image(df, row, p)
        review_paths.append(p.as_posix())
    if not pairs.empty:
        pairs["review_image"] = review_paths
        pairs["order"] = pairs.stratum.map({k: i for i, k in enumerate(keys)})
    detail = pairs.drop(columns=["_a", "_b", "order"], errors="ignore")
    detail.to_csv(args.out / "pairs_detail.csv", index=False, encoding="utf-8")
    out = pd.DataFrame({
        "left_id": detail.get("left_id", []), "right_id": detail.get("right_id", []),
        "grouped": detail.get("grouped", []), "near_duplicate": "", "reference": args.reference,
    })[PAIRS_COLUMNS]
    out.to_csv(out_pairs, index=False, encoding="utf-8")

    # Tóm tắt
    print(f"\nτ = {args.threshold}: {len(df)} ảnh → {labels.max() + 1} cụm")
    main_rows = sw[(sw.threshold == args.threshold) & (sw.time_slice == "all")]
    if not main_rows.empty:
        print(main_rows[["subset", "n_images", "n_scenes_verified", "n_clusters_estimate",
                         "gop_nham", "tach_nham", "precision", "recall"]].to_string(index=False))
    print("\nChọn cặp (seed=%d):" % args.seed)
    print("\n".join(notes))
    print(f"\nĐã ghi: {args.out}/clusters.csv, pairs.csv, pairs_detail.csv, "
          f"threshold_sweep.csv, clusters_per_cell.csv; ảnh ghép ở {args.review_dir}/")


if __name__ == "__main__":
    main()
