# Hợp đồng chung của nhóm (Đề D)

Cả nhóm chốt các quy ước dưới đây trong 10 phút đầu. Sau khi chốt, không ai tự đổi. Cần đổi thì báo cả nhóm và sửa tệp này trước.

## 1. Phân công và tệp sở hữu

Mỗi người chỉ sửa tệp của mình để tránh ghi đè.

| Thành viên | MSSV | Vai trò | Tệp sở hữu |
| --- | --- | --- | --- |
| Đặng Thu Hương | 2A202503047 | Dữ liệu và độ phủ | `data_manifest.csv`, `evidence/quota.csv`, `evidence/observations.csv` |
| Phạm Huỳnh | 2A202603135 | Thuật toán gộp (pHash) | `evidence/clusters.csv` (tệp phụ), cột `grouped` trong `evidence/pairs.csv` |
| Đỗ Quang Tùng | 2A202603108 | Đánh giá và báo cáo | cột `near_duplicate` trong `evidence/pairs.csv`, `README.md`, `submission.json` |

## 2. Mã ảnh (`sample_id`)

Quy tắc: `img-<video_id>-<frame>`

- `video_id`: mã video gốc của bộ dữ liệu, giữ nguyên chữ thường.
- `frame`: số thứ tự khung, viết đủ 4 chữ số (thêm số 0 ở đầu).

Ví dụ: video `b1c66a42`, khung thứ 5 có mã `img-b1c66a42-0005`.

Mã cảnh (`scene_id` trong `observations.csv`, `group_id` trong `data_manifest.csv`) là `video_id`. Ví dụ: `b1c66a42`. Mỗi video được tính là một cảnh đã xác minh (`scene_basis=verified`).

## 3. Thư mục ảnh

```
data/
  pool/
    <video_id>/
      <frame>.jpg
```

Ví dụ: `data/pool/b1c66a42/0005.jpg` tương ứng với `img-b1c66a42-0005`.

Thư mục `data/` nằm trong `.gitignore`. Không đưa ảnh gốc lên GitHub vì `share_allowed=no`.

## 4. Trục độ phủ và danh sách ô

Hai trục: `thoi_diem` × `thoi_tiet`.

| Trục | Giá trị trong nhóm | Giá trị gốc BDD100K |
| --- | --- | --- |
| `thoi_diem` | `ngay` | `daytime` |
| | `dem` | `night` |
| | `chang_vang` | `dawn/dusk` |
| `thoi_tiet` | `quang` | `clear` |
| | `mua` | `rainy` |
| | `suong` | `foggy` |

Tên ô: `<thoi_diem>_<thoi_tiet>`. Có 9 ô:

| | quang | mua | suong |
| --- | --- | --- | --- |
| **ngay** | `ngay_quang` | `ngay_mua` | `ngay_suong` |
| **dem** | `dem_quang` | `dem_mua` | `dem_suong` |
| **chang_vang** | `chang_vang_quang` | `chang_vang_mua` | `chang_vang_suong` |

Ghi `cell_id=unknown` khi ảnh không xếp được vào ô nào. Ví dụ: giá trị gốc là `undefined`, `snowy`, `overcast` hoặc `partly cloudy`. Các ảnh `unknown` được báo riêng và không tính vào ô nào.

## 5. Chỉ tiêu

Mỗi ô cần **3 cảnh** khác nhau (`target=3`). Đơn vị đếm là **cảnh**, không phải ảnh. Danh sách đầy đủ nằm trong `evidence/quota.csv`.

## 6. Quy ước định dạng

- CSV lưu dạng UTF-8 và giữ nguyên dòng tiêu đề của mẫu.
- Cờ đúng/sai ghi `true` hoặc `false` (chữ thường).
- Giá trị chưa biết ghi `unknown`.
- Ngày ghi theo dạng `YYYY-MM-DD`.

## 7. Mốc bàn giao

| Phút | Mốc | Ai giao | Giao gì |
| --- | --- | --- | --- |
| 45 | Mốc 1 | Đặng Thu Hương | `data/pool/`, `data_manifest.csv`, `observations.csv` |
| 75 | Mốc 2 | Phạm Huỳnh | `pairs.csv` (cột `grouped`), `clusters.csv` |
| 100 | Mốc 3 | Đỗ Quang Tùng | `pairs.csv` (cột `near_duplicate`), ma trận kết quả |
| 120 | Nộp | Cả nhóm | README, JSON, CSV đầy đủ |
