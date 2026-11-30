#!/usr/bin/env python3
"""
Day 16 - Track D (Near-Duplicate Coverage) Evaluation & Validation Script.
Designed for Role 3 (Evaluation & Reporting).

Uses Python standard library only so the team can reproduce results in one command:
    python scripts/evaluate_coverage.py

Run built-in self-test using the README mock example:
    python scripts/evaluate_coverage.py --selftest
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

EXPECTED_HEADERS = {
    "data_manifest.csv": [
        "sample_id",
        "source_name",
        "source_url",
        "source_version",
        "source_item_id",
        "access_date",
        "license_ref",
        "rights_status",
        "approved_use",
        "rights_checked_on",
        "rights_checked_by",
        "share_allowed",
        "transformations",
        "checksum",
        "role",
        "group_id",
    ],
    "evidence/quota.csv": ["cell_id", "target"],
    "evidence/observations.csv": ["sample_id", "cell_id", "scene_id"],
    "evidence/pairs.csv": ["left_id", "right_id", "grouped", "near_duplicate", "reference"],
}

VALID_RIGHTS_STATUS = {"allowed", "review", "blocked"}
VALID_SHARE_ALLOWED = {"yes", "no", "review"}
VALID_ROLES = {"train", "dev", "pool", "test", "excluded"}


def read_csv_rows(path: Path, expected_header: List[str], warnings: List[str]) -> List[Dict[str, str]]:
    if not path.exists():
        warnings.append(f"Thiếu tệp bắt buộc: {path}")
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != expected_header:
            warnings.append(
                f"Sai tiêu đề cột ở {path.name}: hiện tại={reader.fieldnames}, chuẩn={expected_header}"
            )
        rows = []
        for row in reader:
            cleaned = {k: (v.strip() if isinstance(v, str) else "") for k, v in row.items() if k is not None}
            if any(cleaned.values()):
                rows.append(cleaned)
        return rows


def parse_bool(val: str) -> Optional[bool]:
    v = val.strip().lower()
    if v == "true":
        return True
    if v == "false":
        return False
    return None


def fmt_ratio(num: int, den: int) -> str:
    if den == 0:
        return f"{num}/{den} (N/A)"
    return f"{num}/{den} ({num / den * 100:.1f}%)"


def evaluate_directory(root: Path) -> Tuple[str, List[str]]:
    warnings: List[str] = []

    # 1. Validate submission.json
    sub_path = root / "submission.json"
    submission: Dict = {}
    if not sub_path.exists():
        warnings.append("Thiếu tệp submission.json")
    else:
        try:
            submission = json.loads(sub_path.read_text(encoding="utf-8-sig"))
            if submission.get("schema") != "day16-codex-v1":
                warnings.append(f"submission.json: schema phải là 'day16-codex-v1', hiện tại='{submission.get('schema')}'")
            if submission.get("track") != "D":
                warnings.append(f"submission.json: track phải là 'D', hiện tại='{submission.get('track')}'")
            if not submission.get("group_id"):
                warnings.append("submission.json: chưa điền 'group_id'")
            if submission.get("status") not in {"completed", "partial"}:
                warnings.append(
                    f"submission.json: status hiện tại là '{submission.get('status')}' (khi nộp cần là 'completed' hoặc 'partial')"
                )
        except json.JSONDecodeError as exc:
            warnings.append(f"submission.json lỗi cú pháp JSON: {exc}")

    # 2. Load CSVs
    manifest_rows = read_csv_rows(root / "data_manifest.csv", EXPECTED_HEADERS["data_manifest.csv"], warnings)
    quota_rows = read_csv_rows(root / "evidence/quota.csv", EXPECTED_HEADERS["evidence/quota.csv"], warnings)
    obs_rows = read_csv_rows(root / "evidence/observations.csv", EXPECTED_HEADERS["evidence/observations.csv"], warnings)
    pair_rows = read_csv_rows(root / "evidence/pairs.csv", EXPECTED_HEADERS["evidence/pairs.csv"], warnings)

    # 3. Validate manifest
    manifest_ids: Set[str] = set()
    manifest_group: Dict[str, str] = {}
    for idx, row in enumerate(manifest_rows, start=2):
        sid = row.get("sample_id", "")
        if not sid:
            warnings.append(f"data_manifest.csv dòng {idx}: thiếu sample_id")
            continue
        if sid in manifest_ids:
            warnings.append(f"data_manifest.csv dòng {idx}: trùng sample_id '{sid}'")
        manifest_ids.add(sid)
        manifest_group[sid] = row.get("group_id", "")

        r_status = row.get("rights_status", "")
        s_allowed = row.get("share_allowed", "")
        role = row.get("role", "")
        if r_status not in VALID_RIGHTS_STATUS:
            warnings.append(f"data_manifest.csv dòng {idx} ({sid}): rights_status='{r_status}' không hợp lệ")
        if s_allowed not in VALID_SHARE_ALLOWED:
            warnings.append(f"data_manifest.csv dòng {idx} ({sid}): share_allowed='{s_allowed}' không hợp lệ")
        if role not in VALID_ROLES:
            warnings.append(f"data_manifest.csv dòng {idx} ({sid}): role='{role}' không hợp lệ")
        if r_status in {"review", "blocked"} and role != "excluded":
            warnings.append(
                f"data_manifest.csv dòng {idx} ({sid}): rights_status='{r_status}' nhưng role='{role}' (cần đưa vào 'excluded')"
            )

    # 4. Parse quota
    quota_order: List[str] = []
    quota_target: Dict[str, int] = {}
    for idx, row in enumerate(quota_rows, start=2):
        cell_id = row.get("cell_id", "")
        target_str = row.get("target", "")
        if not cell_id:
            warnings.append(f"evidence/quota.csv dòng {idx}: thiếu cell_id")
            continue
        if cell_id == "unknown":
            warnings.append(f"evidence/quota.csv dòng {idx}: không nên đặt chỉ tiêu cho cell_id='unknown'")
        try:
            target = int(target_str)
            if target <= 0:
                warnings.append(f"evidence/quota.csv dòng {idx} ({cell_id}): target={target} phải là số nguyên dương")
        except ValueError:
            warnings.append(f"evidence/quota.csv dòng {idx} ({cell_id}): target='{target_str}' không phải số nguyên")
            continue
        if cell_id in quota_target:
            warnings.append(f"evidence/quota.csv dòng {idx}: trùng cell_id '{cell_id}'")
        else:
            quota_order.append(cell_id)
        quota_target[cell_id] = target

    # 5. Aggregate observations
    cell_samples: Dict[str, Set[str]] = defaultdict(set)
    cell_scenes: Dict[str, Set[str]] = defaultdict(set)
    cell_unknown_scene_samples: Dict[str, Set[str]] = defaultdict(set)
    sample_scenes: Dict[str, Set[str]] = defaultdict(set)

    unknown_cell_samples: Set[str] = set()
    unknown_scene_samples: Set[str] = set()
    unlisted_cells: Set[str] = set()

    for idx, row in enumerate(obs_rows, start=2):
        sid = row.get("sample_id", "")
        cid = row.get("cell_id", "")
        scid = row.get("scene_id", "")
        if not sid:
            warnings.append(f"evidence/observations.csv dòng {idx}: thiếu sample_id")
            continue
        if manifest_ids and sid not in manifest_ids:
            warnings.append(f"evidence/observations.csv dòng {idx}: sample_id '{sid}' không có trong data_manifest.csv")
        if scid:
            sample_scenes[sid].add(scid)

        if cid == "unknown" or not cid:
            unknown_cell_samples.add(sid)
            if scid == "unknown" or not scid:
                unknown_scene_samples.add(sid)
            continue

        if cid not in quota_target:
            unlisted_cells.add(cid)

        cell_samples[cid].add(sid)
        if scid == "unknown" or not scid:
            unknown_scene_samples.add(sid)
            cell_unknown_scene_samples[cid].add(sid)
        else:
            cell_scenes[cid].add(scid)

    for cid in sorted(unlisted_cells):
        warnings.append(f"evidence/observations.csv có cell_id='{cid}' nhưng chưa được khai báo trong evidence/quota.csv")

    # 6. Build Coverage Matrix
    lines: List[str] = []
    lines.append("# Báo cáo đánh giá độ phủ & chất lượng gộp (Track D)")
    lines.append("")
    lines.append("## 1. Ma trận độ phủ: Trước khi gộp (ảnh) vs Sau khi gộp (cảnh)")
    lines.append("")
    lines.append("| Ô (`cell_id`) | Số ảnh trước gộp | Số cảnh sau gộp | Chỉ tiêu (cảnh) | Thiếu (cảnh) | Ảnh `scene_id=unknown` trong ô |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")

    total_imgs_in_cells = 0
    total_scenes_in_cells = 0
    total_target = 0
    total_missing = 0
    total_unknown_scene_in_cells = 0

    for cid in quota_order:
        n_img = len(cell_samples[cid])
        n_scene = len(cell_scenes[cid])
        target = quota_target[cid]
        missing = max(0, target - n_scene)
        n_unk_sc = len(cell_unknown_scene_samples[cid])

        total_imgs_in_cells += n_img
        total_scenes_in_cells += n_scene
        total_target += target
        total_missing += missing
        total_unknown_scene_in_cells += n_unk_sc

        lines.append(f"| `{cid}` | {n_img} | {n_scene} | {target} | {missing} | {n_unk_sc} |")

    lines.append(
        f"| **Tổng (tính theo lượt ô)** | **{total_imgs_in_cells}** | **{total_scenes_in_cells}** | "
        f"**{total_target}** | **{total_missing}** | **{total_unknown_scene_in_cells}** |"
    )
    lines.append("")

    all_unique_samples_known_cells = set().union(*[cell_samples[c] for c in quota_order]) if quota_order else set()
    all_unique_scenes_known_cells = set().union(*[cell_scenes[c] for c in quota_order]) if quota_order else set()
    lines.append(
        f"- **Tổng mẫu duy nhất trong các ô có chỉ tiêu**: {len(all_unique_samples_known_cells)} ảnh "
        f"→ **{len(all_unique_scenes_known_cells)} cảnh** duy nhất."
    )
    lines.append(
        f"- **Báo riêng `unknown`**: {len(unknown_cell_samples)} ảnh có `cell_id=unknown`, "
        f"{len(unknown_scene_samples)} ảnh có `scene_id=unknown`."
    )
    lines.append(
        f"- **Tổng số cảnh thiếu (tính theo lượt cảnh trong từng ô)**: **{total_missing} cảnh** "
        f"(trên tổng chỉ tiêu {total_target} lượt cảnh)."
    )
    lines.append("")

    # 7. Evaluate Pairs
    tp = fp = fn = tn = 0
    unreviewed = 0
    false_merges: List[Dict[str, str]] = []
    suspect_cross_scene: List[Dict[str, str]] = []

    for idx, row in enumerate(pair_rows, start=2):
        left_id = row.get("left_id", "")
        right_id = row.get("right_id", "")
        grouped = parse_bool(row.get("grouped", ""))
        near_dup = parse_bool(row.get("near_duplicate", ""))
        ref = row.get("reference", "")

        if manifest_ids:
            if left_id and left_id not in manifest_ids:
                warnings.append(f"evidence/pairs.csv dòng {idx}: left_id '{left_id}' không có trong data_manifest.csv")
            if right_id and right_id not in manifest_ids:
                warnings.append(f"evidence/pairs.csv dòng {idx}: right_id '{right_id}' không có trong data_manifest.csv")

        if grouped is None:
            warnings.append(f"evidence/pairs.csv dòng {idx}: grouped='{row.get('grouped')}' phải là true/false")
            continue

        # Check cross-scene suspect even before manual review
        l_scenes = {s for s in sample_scenes.get(left_id, set()) if s and s != "unknown"}
        r_scenes = {s for s in sample_scenes.get(right_id, set()) if s and s != "unknown"}
        if grouped and l_scenes and r_scenes and l_scenes.isdisjoint(r_scenes):
            suspect_cross_scene.append(
                {
                    "left_id": left_id,
                    "right_id": right_id,
                    "left_scene": ",".join(sorted(l_scenes)),
                    "right_scene": ",".join(sorted(r_scenes)),
                    "near_duplicate": row.get("near_duplicate", ""),
                    "reference": ref,
                }
            )

        if near_dup is None:
            unreviewed += 1
            if row.get("near_duplicate", "") != "":
                warnings.append(
                    f"evidence/pairs.csv dòng {idx}: near_duplicate='{row.get('near_duplicate')}' phải là true/false"
                )
            continue

        if grouped and near_dup:
            tp += 1
        elif grouped and not near_dup:
            fp += 1
            false_merges.append(
                {
                    "left_id": left_id,
                    "right_id": right_id,
                    "left_scene": ",".join(sorted(l_scenes)) or "unknown",
                    "right_scene": ",".join(sorted(r_scenes)) or "unknown",
                    "reference": ref,
                }
            )
        elif not grouped and near_dup:
            fn += 1
        else:
            tn += 1

    reviewed_total = tp + fp + fn + tn
    grouped_total = tp + fp

    lines.append("## 2. Đánh giá thuật toán gộp (`evidence/pairs.csv`)")
    lines.append("")
    lines.append(f"- Tổng số cặp trong `pairs.csv`: **{len(pair_rows)}** (đã kiểm bằng mắt: **{reviewed_total}**, chưa kiểm: **{unreviewed}**).")
    lines.append(f"- Gộp đúng (`grouped=true`, `near_duplicate=true`): **{tp}**")
    lines.append(f"- **Gộp sai (`grouped=true`, `near_duplicate=false`)**: **{fp}**")
    lines.append(f"- Bỏ sót gộp (`grouped=false`, `near_duplicate=true`): **{fn}**")
    lines.append(f"- Không gộp đúng (`grouped=false`, `near_duplicate=false`): **{tn}**")
    lines.append(f"- Tỷ lệ gộp sai trên các cặp được gộp: **{fmt_ratio(fp, grouped_total)}**")
    lines.append(f"- Độ chính xác gộp (Precision): **{fmt_ratio(tp, grouped_total)}**")
    lines.append(f"- Độ phủ gộp (Recall trên tập đã kiểm): **{fmt_ratio(tp, tp + fn)}**")
    lines.append("")

    if false_merges:
        lines.append("### Danh sách ca gộp sai đã xác nhận (`grouped=true`, `near_duplicate=false`)")
        lines.append("")
        lines.append("| `left_id` | `right_id` | `scene_id` trái | `scene_id` phải | `reference` |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item in false_merges:
            lines.append(
                f"| `{item['left_id']}` | `{item['right_id']}` | `{item['left_scene']}` | "
                f"`{item['right_scene']}` | `{item['reference']}` |"
            )
        lines.append("")

    if suspect_cross_scene:
        lines.append("### Gợi ý ưu tiên kiểm bằng mắt (được gộp nhưng khác `scene_id` thật)")
        lines.append("")
        lines.append("| `left_id` | `right_id` | `scene_id` trái | `scene_id` phải | `near_duplicate` hiện tại |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item in suspect_cross_scene:
            lines.append(
                f"| `{item['left_id']}` | `{item['right_id']}` | `{item['left_scene']}` | "
                f"`{item['right_scene']}` | `{item['near_duplicate'] or '(chưa điền)'}` |"
            )
        lines.append("")

    # 8. Validation warnings
    lines.append("## 3. Kiểm tra hợp lệ bài nộp (Preflight Check)")
    lines.append("")
    if not warnings:
        lines.append("- Tất cả kiểm tra hợp lệ đều **ĐẠT (0 cảnh báo)**.")
    else:
        for w in warnings:
            lines.append(f"- [CẢNH BÁO] {w}")
    lines.append("")

    return "\n".join(lines), warnings


def run_selftest() -> int:
    """Test on the exact mock dataset from README.md."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "evidence").mkdir(parents=True, exist_ok=True)

        (root / "submission.json").write_text(
            json.dumps(
                {
                    "schema": "day16-codex-v1",
                    "group_id": "NHOM-DEMO",
                    "track": "D",
                    "status": "completed",
                    "protocol": {
                        "pool": "kho-demo-v1",
                        "evaluation_unit": "scene",
                        "baseline": {"name": "Đếm ảnh trước khi gộp", "seed": None},
                        "proposed": {"name": "Đếm cảnh sau khi gộp", "seed": None},
                        "split_rule": "So sánh hai cách đếm trên cùng tập ảnh và cùng các ô.",
                        "verification_rule": "Đối chiếu mã cảnh và xem lại cặp ảnh gần trùng.",
                        "scene_basis": "verified",
                        "coverage_axes": ["thoi_diem", "thoi_tiet"],
                        "grouping_rule": "Dùng mã cảnh đã xác minh để gộp.",
                    },
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        (root / "data_manifest.csv").write_text(
            "sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,"
            "rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,"
            "transformations,checksum,role,group_id\n"
            "img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,"
            "allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01\n"
            "img-02,DuLieuDemo,https://example.org/day16-demo,v1,goc-02,2026-11-29,Giay-phep-demo,"
            "allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01\n"
            "img-03,DuLieuDemo,https://example.org/day16-demo,v1,goc-03,2026-11-29,Giay-phep-demo,"
            "allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,unknown\n",
            encoding="utf-8",
        )

        (root / "evidence/quota.csv").write_text(
            "cell_id,target\n"
            "dem_mua,2\n"
            "dem_suong,1\n",
            encoding="utf-8",
        )

        (root / "evidence/observations.csv").write_text(
            "sample_id,cell_id,scene_id\n"
            "img-01,dem_mua,scene-01\n"
            "img-02,dem_mua,scene-01\n"
            "img-03,unknown,unknown\n",
            encoding="utf-8",
        )

        (root / "evidence/pairs.csv").write_text(
            "left_id,right_id,grouped,near_duplicate,reference\n"
            "img-01,img-02,true,true,README.md\n",
            encoding="utf-8",
        )

        report, warnings = evaluate_directory(root)
        print(report)
        assert not warnings, f"Unexpected warnings in selftest: {warnings}"
        assert "| `dem_mua` | 2 | 1 | 2 | 1 | 0 |" in report
        assert "| `dem_suong` | 0 | 0 | 1 | 1 | 0 |" in report
        assert "1 ảnh có `cell_id=unknown`" in report
        print("[SELFTEST OK] Script hoạt động đúng với dữ liệu giả trong README.md.")
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Đánh giá ma trận độ phủ & chất lượng gộp cho Day 16 Track D."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Thư mục gốc chứa submission.json, data_manifest.csv và evidence/",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Tùy chọn: lưu báo cáo Markdown ra tệp.",
    )
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Chạy thử trên dữ liệu giả lập của README.md.",
    )
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    report, warnings = evaluate_directory(args.root)
    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
        print(f"Đã lưu báo cáo vào: {args.out}")
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
