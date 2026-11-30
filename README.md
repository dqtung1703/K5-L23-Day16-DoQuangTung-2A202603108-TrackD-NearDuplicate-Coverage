# Day 16 · Đề D · Tìm lỗ hổng độ phủ do ảnh gần trùng

So sánh số ảnh trước khi gộp với số cảnh khác nhau sau khi gộp. Tìm các điều kiện còn thiếu và đề xuất thu bù. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề D. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Khai báo các trục trong `protocol.coverage_axes`, ví dụ thời điểm × thời tiết. Trong `evidence/quota.csv`, mỗi dòng ghi một ô cần đo (`cell_id`) và số cảnh mục tiêu (`target`, số nguyên dương). Giữ cả ô có chỉ tiêu nhưng chưa có ảnh.
- Trong `evidence/observations.csv`, điền một dòng cho mỗi cặp mẫu và ô. Ghi `cell_id=unknown` nếu chưa biết điều kiện, hoặc `scene_id=unknown` nếu chưa biết cảnh. Đặt chỉ tiêu cho các ô đã định nghĩa.
- Dùng `scene_basis=verified` khi đã xác minh cảnh. Khi cả `scene_id` và `group_id` của manifest cùng chỉ một cảnh, dùng cùng mã. Dùng `scene_basis=estimate` nếu chỉ có cụm ảnh ước lượng và nêu giới hạn.
- Trong `evidence/pairs.csv`, `grouped` cho biết thuật toán đã gộp cặp hay chưa. `near_duplicate` cho biết kết quả kiểm bằng mắt. Một ca gộp sai có `grouped=true` và `near_duplicate=false`. Nếu chưa gặp ca này, ghi số cặp đã kiểm và giới hạn.
- Báo số ảnh trước gộp, số cảnh sau gộp, số cảnh thiếu từng ô và kế hoạch thu bù. Nếu một cảnh thuộc nhiều ô, tổng thiếu tính theo lượt cảnh trong ô.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "D",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "scene",
    "baseline": {
      "name": "Đếm ảnh trước khi gộp",
      "seed": null
    },
    "proposed": {
      "name": "Đếm cảnh sau khi gộp",
      "seed": null
    },
    "split_rule": "So sánh hai cách đếm trên cùng tập ảnh và cùng các ô.",
    "verification_rule": "Đối chiếu mã cảnh và xem lại cặp ảnh gần trùng.",
    "scene_basis": "verified",
    "coverage_axes": [
      "thoi_diem",
      "thoi_tiet"
    ],
    "grouping_rule": "Dùng mã cảnh đã xác minh để gộp."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/quota.csv`

```csv
cell_id,target
dem_mua,2
dem_suong,1
```

`evidence/observations.csv`

```csv
sample_id,cell_id,scene_id
img-01,dem_mua,scene-01
img-02,dem_mua,scene-01
img-03,unknown,unknown
```

`evidence/pairs.csv`

```csv
left_id,right_id,grouped,near_duplicate,reference
img-01,img-02,true,true,README.md
```

Ô `dem_mua` có 2 ảnh thuộc 1 cảnh, còn thiếu 1 cảnh. Ô `dem_suong` có 0 ảnh, còn thiếu 1 cảnh. `unknown` được báo riêng.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

- **Phạm vi và vấn đề:** Trong các bộ dữ liệu camera hành trình, nhiều khung hình liên tiếp được trích xuất từ cùng một video/chuyến xe nên gần trùng nhau. Nếu chỉ đếm số lượng ảnh thô trên từng điều kiện môi trường, nhóm thu thập dễ bị "ảo giác đủ dữ liệu" trong khi số cảnh độc lập thực sự còn rất ít hoặc trống hoàn toàn ở các điều kiện khó (như ban đêm, mưa, sương mù).
- **Giả thuyết:** Khi chuyển đơn vị đánh giá từ **ảnh** (trước gộp) sang **cảnh độc lập** (sau gộp theo `video_id` đã xác minh) trên lưới 9 ô `thoi_diem × thoi_tiet`, sẽ bộc lộ rõ các lỗ hổng độ phủ thực sự; đồng thời khi kiểm chứng thuật toán gộp ảnh gần trùng bằng **pHash**, các ca gộp sai (`grouped=true, near_duplicate=false`) sẽ tập trung ở các ảnh tối (ban đêm) hoặc bối cảnh bố cục toàn cục tương đồng (ví dụ xe dừng đèn đỏ ở hai video khác nhau).
- **Tài liệu kỹ thuật đã đọc:**
  1. Christoph Zauner (2010), *"Implementation and Benchmarking of Perceptual Image Hash Functions"* — Phân tích cơ chế biến đổi DCT tần số thấp của pHash: bền vững với biến đổi nhỏ giữa các khung hình liên tiếp nhưng dễ phát sinh trùng giả (false positive) khi độ tương phản thấp (ảnh đêm) hoặc cấu trúc sáng-tối toàn cục tương tự.
  2. Fisher Yu et al. (CVPR 2020), *"BDD100K: A Diverse Driving Dataset for Heterogeneous Multitask Learning"* — Trình bày cấu trúc dữ liệu lái xe đa điều kiện theo các thuộc tính `timeofday` và `weather`, trong đó mỗi video là một cảnh/đoạn hành trình độc lập.
- **Lý do chọn phương pháp:** Không coi số cụm pHash là số cảnh thật. Nhóm dùng `video_id` gốc của BDD100K làm mã cảnh đã xác minh (`scene_basis=verified`) để đo độ phủ chính xác, còn pHash được đem đối chiếu với `scene_id` thật và kiểm bằng mắt trên [evidence/pairs.csv](evidence/pairs.csv) để đo độ tin cậy gộp.

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu:** BDD100K MOT `val` (200 video gốc được đọc thuộc tính `timeofday` và `weather` qua HTTP Range bằng [scripts/bdd_conditions.py](scripts/bdd_conditions.py), sau đó chọn 20 video đại diện với `seed=16` bằng [scripts/build_pool.py](scripts/build_pool.py)). Chi tiết từng mẫu (URL nguồn, phiên bản, ngày truy cập, mã băm SHA-256, giấy phép, người kiểm quyền) được ghi đầy đủ trong [data_manifest.csv](data_manifest.csv) và danh sách 20 video trong [evidence/selected_videos.csv](evidence/selected_videos.csv).
- **Quy ước định danh và phân ô:** Theo [HOP_DONG_NHOM.md](HOP_DONG_NHOM.md), mỗi mẫu có `sample_id` dạng `img-<video_id>-<frame>`, `scene_id = video_id` (`scene_basis=verified`). Hai trục độ phủ là `thoi_diem` (`ngay`, `dem`, `chang_vang`) × `thoi_tiet` (`quang`, `mua`, `suong`) gồm 9 ô trong [evidence/quota.csv](evidence/quota.csv) với chỉ tiêu **3 cảnh/ô** (tổng chỉ tiêu 27 lượt cảnh). Các ảnh thuộc điều kiện ngoài 9 ô (như `undefined`, `snowy`, `overcast`, `partly cloudy`) được gán `cell_id=unknown` và báo riêng.
- **Quy mô tập phân tích:** **278 ảnh** trích liên tiếp từ **20 video/cảnh duy nhất** (tất cả đều `role=pool`, `rights_status=allowed`). Sau bước kiểm tra nhãn `timeofday`/`weather` bằng mắt ([evidence/label_check.csv](evidence/label_check.csv), khớp 17/20 video), 2 video có nhãn BDD tranh chấp (`b20d494a-cdebe83e` và `b1d59b1f-a38aec79`) được chuyển sang `cell_id=unknown`:
  - **224 ảnh** thuộc **15 cảnh** nằm trong 9 ô có chỉ tiêu.
  - **54 ảnh** thuộc **5 cảnh** có `cell_id=unknown` (0 ảnh có `scene_id=unknown`).
- **Quyền sử dụng và bảo vệ dữ liệu:** Ảnh gốc lưu cục bộ trong `data/` và được loại trừ khỏi Git qua `.gitignore` (`share_allowed=no`), chỉ chia sẻ metadata, bảng minh chứng và báo cáo theo đúng điều khoản sử dụng BDD100K.

### Cài đặt và chạy lại

- **Môi trường:** Python `3.12`. Thư viện cho bước tạo pool & gộp pHash khai báo trong [requirements.txt](requirements.txt) (`Pillow`, `ImageHash`, `numpy`, `requests`). Script đánh giá độ phủ [scripts/evaluate_coverage.py](scripts/evaluate_coverage.py) chỉ dùng thư viện chuẩn Python.
- **Bước chạy lại 1 lệnh khi demo (tái lập ma trận độ phủ, đánh giá `pairs.csv` & kiểm tra hợp lệ bài nộp):**
  ```bash
  python scripts/evaluate_coverage.py
  ```
- **Chạy lại toàn bộ đường ống (nếu cần tái tạo ảnh & cụm pHash cục bộ):**
  ```bash
  pip install -r requirements.txt
  python scripts/build_pool.py
  python scripts/phash_group.py
  python scripts/evaluate_coverage.py
  ```

### Đối chứng và kết quả

- **Đối chứng (Baseline):** Đếm số **ảnh** trước khi gộp trên từng ô trong 9 ô của [evidence/quota.csv](evidence/quota.csv).
- **Đề xuất (Proposed):** Đếm số **cảnh** duy nhất (`scene_id`, `scene_basis=verified`) sau khi gộp trên cùng tập ảnh [evidence/observations.csv](evidence/observations.csv), đồng thời đối chiếu với số cụm ước lượng từ pHash tại `tau=10` ([evidence/clusters_per_cell.csv](evidence/clusters_per_cell.csv)) để kiểm chứng độ tin cậy gộp.
- **Đơn vị đếm:** Ảnh (trước gộp) so với **Cảnh** (sau gộp). Tổng số cảnh thiếu được tính theo lượt cảnh trong từng ô.

#### 1. Ma trận độ phủ (từ `python scripts/evaluate_coverage.py` & `evidence/clusters_per_cell.csv`)

| Ô (`cell_id`) | Số ảnh trước gộp | Số cụm pHash (`tau=10`, ước lượng) | Số cảnh sau gộp (`verified`) | Chỉ tiêu (cảnh) | Thiếu (cảnh) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ngay_quang` | 48 | 12 | 4 | 3 | 0 |
| `ngay_mua` | 40 | 15 | 2 | 3 | 1 |
| `ngay_suong` | 0 | 0 | 0 | 3 | 3 |
| `dem_quang` | 60 | 15 | 5 | 3 | 0 |
| `dem_mua` | 40 | 18 | 1 | 3 | 2 |
| `dem_suong` | 0 | 0 | 0 | 3 | 3 |
| `chang_vang_quang` | 24 | 3 | 2 | 3 | 1 |
| `chang_vang_mua` | 12 | 11 | 1 | 3 | 2 |
| `chang_vang_suong` | 0 | 0 | 0 | 3 | 3 |
| **Tổng (theo lượt ô)** | **224** | **74** | **15** | **27** | **15** |

- **Báo riêng nhóm `unknown`:** **54 ảnh** có `cell_id=unknown` (thuộc **5 cảnh** thật, pHash `tau=10` ước lượng 18 cụm — gồm 3 video điều kiện ngoài 9 ô và 2 video tranh chấp nhãn từ [evidence/label_check.csv](evidence/label_check.csv)), **0 ảnh** có `scene_id=unknown`. Tổng toàn bộ pool: **278 ảnh** → **20 cảnh thật** (pHash `tau=10` ước lượng **92 cụm**).
- **Nhận xét cốt lõi:**
  - Nếu chỉ đếm ảnh trước gộp, các ô mưa và chạng vạng có vẻ rất nhiều dữ liệu (`ngay_mua`: 40 ảnh, `dem_mua`: 40 ảnh, `chang_vang_quang`: 24 ảnh, `chang_vang_mua`: 12 ảnh), nhưng thực tế chỉ có lần lượt **2**, **1**, **2** và **1 cảnh** (thiếu 1, 2, 1 và 2 cảnh).
  - Nếu nhầm lẫn coi **số cụm pHash** (`tau=10`) là số cảnh thật, `dem_mua` bị thổi phồng thành **18 cụm**, `ngay_mua` thành **15 cụm**, `chang_vang_mua` thành **11 cụm**, và `chang_vang_quang` thành **3 cụm** (tưởng đủ chỉ tiêu `target=3` dù thực tế chỉ có 2 cảnh) — che khuất hoàn toàn lỗ hổng độ phủ.
  - Cả 3 ô sương mù (`ngay_suong`, `dem_suong`, `chang_vang_suong`) đều **0 ảnh / 0 cảnh**, chiếm **9/15 cảnh thiếu**.

#### 2. Quét ngưỡng pHash trên toàn bộ pool ([evidence/threshold_sweep.csv](evidence/threshold_sweep.csv))

| Ngưỡng Hamming (`tau`) | Số cụm ước lượng (vs 20 cảnh thật) | Gộp đúng (`TP`) | Gộp sai (`FP`) | Tách nhầm (`FN`) | Precision | Recall |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 206 | 272 | 0 | 1947 | `272/272` (100.0%) | `272/2219` (12.3%) |
| 8 | 126 | 680 | 0 | 1539 | `680/680` (100.0%) | `680/2219` (30.6%) |
| **10 (chính)** | **92** | **861** | **0** | **1358** | **`861/861` (100.0%)** | **`861/2219` (38.8%)** |
| 12 | 70 | 1256 | 0 | 963 | `1256/1256` (100.0%) | `1256/2219` (56.6%) |
| **14 (bùng nổ lỗi)** | **52** | **1623** | **1526** | **596** | **`1623/3149` (51.5%)** | **`1623/2219` (73.1%)** |
| 16 | 34 | 1973 | 6939 | 246 | `1973/8912` (22.1%) | `1973/2219` (88.9%) |

#### 3. Kết quả kiểm bằng mắt 34 cặp phân tầng ([evidence/pairs.csv](evidence/pairs.csv) & [evidence/pairs_detail.csv](evidence/pairs_detail.csv))

- Tổng số cặp đã kiểm bằng mắt: **34/34** (gồm 28 cặp lấy mẫu phân tầng tại `tau=10` và 6 cặp minh họa gộp nhầm tại `tau=14`).
- Gộp đúng (`grouped=true, near_duplicate=true`): **13/34** (38.2%).
- **Gộp sai (`grouped=true, near_duplicate=false`)**: **6/19** (31.6% trên các cặp được gộp; toàn bộ 6 ca đều phát sinh ở nhóm `tau=14`).
- Bỏ sót gộp (`grouped=false, near_duplicate=true`): **11/24** (45.8% trên các cặp cùng cảnh thực tế; chủ yếu ở video mưa/đêm tại `tau=10`).
- Không gộp đúng (`grouped=false, near_duplicate=false`): **4/10** (40.0% trên các cặp khác cảnh).
- Precision trên tập đã kiểm: **13/19 (68.4%)**; Recall trên tập đã kiểm: **13/24 (54.2%)**.

#### 4. Kế hoạch thu bù cho 15 cảnh còn thiếu

| Nhóm ô thiếu | Số cảnh cần thu bù | Nguồn thu / lọc đề xuất | Quy tắc chống lặp |
| --- | ---: | --- | --- |
| `ngay_suong`, `dem_suong`, `chang_vang_suong` | 9 cảnh (3/ô) | BDD100K MOT `val` hầu như trống sương mù → lọc từ tập `train` của BDD100K (`weather=foggy`) hoặc bổ sung từ bộ lái xe có thời tiết xấu (ACDC / SeeingThroughFog) sau khi kiểm giấy phép. | Mỗi chuyến/video chỉ lấy tối đa **1–2 khung hình**, cách nhau ít nhất 10 giây; gắn `scene_id = video_id` ngay từ lúc thu. |
| `dem_mua`, `chang_vang_mua` | 4 cảnh (2/ô) | Lọc thêm video `rainy` + `night`/`dawn/dusk` từ BDD100K `train` (loại trừ toàn bộ `video_id` đã dùng trong pool). | Chỉ giữ tối đa **1–2 khung/video**, không lấy chuỗi khung liên tiếp khi xe dừng hoặc chạy chậm. |
| `ngay_mua`, `chang_vang_quang` | 2 cảnh (1/ô) | Lọc thêm 1 video `daytime` + `rainy` và 1 video `dawn/dusk` + `clear` (xác minh nhãn bằng mắt như `label_check.csv`) từ BDD100K `train` khác các `video_id` hiện có. | Kiểm tra trùng `video_id` và kiểm nhãn ánh sáng bằng mắt trước khi thêm vào `data_manifest.csv`. |

### Phân tích lỗi và bước tiếp theo

- **Ca gộp sai tiêu biểu 1 — Bố cục sáng-tối toàn cục tương đồng (`tau=14`, Hamming = 16):**
  - Cặp `img-b1e1a7b8-65ec7612-0097` (`ngay_mua`, làn đón khách sân bay có mái che tối phía trên, xe SUV xanh phía trước) và `img-b202cae2-672e61c5-0097` (`ngay_quang`, đường cao tốc đi dưới gầm cầu vượt phía sau xe buýt vàng).
  - *Nguyên nhân:* Cả hai khung hình đều có dải tối ở mép trên (mái che / gầm cầu), dải tối ở mép dưới (taplô) và dải sáng ở giữa. Vì pHash chỉ giữ hệ số DCT tần số thấp trên ảnh mức xám, khoảng cách Hamming chỉ là 16 nên hai cảnh khác hẳn địa điểm và thời tiết bị gộp chung cụm khi nới ngưỡng lên `tau=14`.
- **Ca gộp sai tiêu biểu 2 — Hiệu ứng nối chuỗi bắc cầu Union-Find (`tau=14`, Hamming = 32):**
  - Cặp `img-b20d494a-cdebe83e-0100` (`unknown` sau kiểm nhãn — nhánh rẽ cầu có cọc tiêu cam lúc trời sáng/hoàng hôn) và `img-b2331b83-648e56ca-0099` (`dem_quang`, đường phố ban đêm phía sau đuôi xe phanh đỏ).
  - *Nguyên nhân:* Dù khoảng cách Hamming trực tiếp giữa hai ảnh tới 32 (> 14), thuật toán Union-Find vẫn gộp chúng vào cùng 1 cụm thông qua chuỗi các khung hình trung gian cách nhau ≤ 14. Chính hiệu ứng bắc cầu này làm số cặp gộp sai vọt từ **0** (`tau=12`) lên **1.526** (`tau=14`) trong [evidence/threshold_sweep.csv](evidence/threshold_sweep.csv).
- **Ca tách nhầm tiêu biểu (`tau=10`, `grouped=false, near_duplicate=true`):**
  - Cặp `img-b2036451-aa924fd1-0102` và `img-b2036451-aa924fd1-0103` (`chang_vang_mua`, cách nhau đúng 1 khung hình, Hamming = 30) cùng chụp hai chiếc SUV đỗ ven đường nhưng bị lệch góc và lóa đèn nhẹ; tương tự các cặp mưa đêm của video `b20eae11-18cd8ca2` bị cần gạt nước và phản xạ mặt đường ướt đẩy Hamming lên 14–38.
- **Hướng xử lý và kiểm chứng tiếp theo:**
  - Thay Union-Find (liên kết đơn dễ nối chuỗi) bằng phân cụm có điều kiện đường kính tối đa (complete-linkage / medoid) hoặc kiểm tra bước 2 bằng embedding ngữ nghĩa (CLIP/DINOv2) với ngưỡng cosine.
  - Luôn khóa điều kiện **không gộp khác ô** (`timeofday`/`weather`) và tận dụng metadata (`video_id`, mốc thời gian) để đảm bảo `scene_basis=verified`.

### Demo và đóng góp

| Thành viên | MSSV | Vai trò & tệp sở hữu | Đóng góp chính |
| --- | --- | --- | --- |
| Đặng Thu Hương | 2A202503047 | Dữ liệu & độ phủ (`HOP_DONG_NHOM.md`, `data_manifest.csv`, `evidence/quota.csv`, `evidence/observations.csv`, `evidence/selected_videos.csv`, `evidence/label_check.csv`, `scripts/bdd_conditions.py`, `scripts/build_pool.py`, `scripts/label_check_sheet.py`) | Chốt hợp đồng nhóm, lấy mẫu 20 video / 278 khung hình BDD100K MOT `val` qua HTTP Range, kiểm nhãn bằng mắt (`label_check.csv`, chuyển 2 video tranh chấp sang `unknown`), ghi SHA-256 & kiểm quyền sử dụng, gán ô & `scene_id` xác minh. |
| Phạm Huỳnh | 2A202603135 | Thuật toán gộp (`scripts/phash_group.py`, `evidence/clusters.csv`, `evidence/clusters_per_cell.csv`, `evidence/threshold_sweep.csv`, `evidence/pairs_detail.csv`, cột `grouped` trong `evidence/pairs.csv`) | Cài đặt pHash + Union-Find, quét ngưỡng `tau=2..16` đối chiếu với `video_id` thật, cập nhật thống kê theo ô sau kiểm nhãn, lấy mẫu phân tầng 34 cặp và xuất ảnh ghép kiểm bằng mắt. |
| Đỗ Quang Tùng | 2A202603108 | Đánh giá & báo cáo (`scripts/evaluate_coverage.py`, cột `near_duplicate` trong `evidence/pairs.csv`, `README.md`, `submission.json`) | Viết script đánh giá ma trận độ phủ & kiểm tra hợp lệ bài nộp, kiểm bằng mắt 34/34 cặp ảnh, phân tích lỗi gộp sai/tách nhầm, soạn kế hoạch thu bù và hoàn thiện báo cáo. |

- **Bước chạy demo:** Chạy `python scripts/evaluate_coverage.py` trực tiếp trên repo để in ma trận độ phủ 9 ô (224 ảnh → 15 cảnh, thiếu 15/27 cảnh; 54 ảnh `unknown`), kết quả kiểm 34/34 cặp (`6/19` gộp sai ở `tau=14`, `11/24` bỏ sót ở `tau=10`) và Preflight Check đạt **0 cảnh báo**.
- **Giải thích ca sai khi demo:** Khi nới ngưỡng pHash lên `tau=14` để giảm tách nhầm, thuật toán gộp nhầm ảnh sân bay mưa ban ngày (`img-b1e1a7b8-65ec7612-0097`) với ảnh gầm cầu cao tốc nắng (`img-b202cae2-672e61c5-0097`) vì cùng bố cục dải tối trên/dưới (Hamming = 16), và thậm chí nối chuỗi Union-Find gộp cả ảnh nhánh cầu trời sáng/hoàng hôn (`img-b20d494a-cdebe83e-0100`, `unknown` sau kiểm nhãn) với ảnh đường phố ban đêm (`img-b2331b83-648e56ca-0099`, Hamming = 32) — chứng minh không thể dùng số cụm pHash thay cho số cảnh đã xác minh.
