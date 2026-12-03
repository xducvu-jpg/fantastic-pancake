# [ĐIỀN M2: tên dự án]

Mẫu dự án học phần **Thống kê Y sinh và Khoa học Dữ liệu (BSDS)**.

> **Tạo repo nhóm:** bấm **Use this template** → **Create a new repository** → chọn **Private**, rồi mời thành viên và giảng viên.
> **Không đưa dữ liệu bệnh nhân, thông tin cá nhân, dữ liệu có thoả thuận truy cập hoặc khoá bí mật lên GitHub.**
> Sau khi tạo repo nhóm, xoá khối hướng dẫn này và thay tiêu đề.

## 1. Mục tiêu dự án
[ĐIỀN M2: bài toán y sinh và câu hỏi nghiên cứu chính]

## 2. Mô tả dữ liệu
[ĐIỀN M2: nguồn gốc, cỡ mẫu, biến chính, giấy phép]

## 3. Quy trình làm việc
Dữ liệu thô → `notebooks/01_cleaning` → `02_eda` → `03_inference` → `reports/`.

[ĐIỀN M3: mô tả các bước riêng của nhóm]

## 4. Cài đặt và thực thi
Cần Python 3.12 trở lên, Git và `make`.

```bash
make setup               # tạo .venv và cài thư viện
make data                # chạy script lấy hoặc sinh dữ liệu
make analysis            # chạy notebook theo thứ tự
make report              # sinh báo cáo tiến độ
make check               # kiểm tra theo mốc ghi trong project.yml
make check M=M4          # kiểm tra theo mốc chỉ định
make export              # xuất case study (cần đủ điều kiện, xem dưới)
```

Kết quả mỗi mục kiểm tra là `ĐẠT`, `LỖI` hoặc `CHƯA KIỂM TRA`. Nếu GitHub Actions không chạy được, chạy `make check` ở máy và dán kết quả vào PR.

## 5. Giới hạn của nghiên cứu
[ĐIỀN M4: cỡ mẫu, sai lệch dữ liệu, phạm vi áp dụng]

---

## Lộ trình nộp

| Mốc | Tuần | Biểu mẫu và sản phẩm |
|---|---|---|
| M1 | 4 | `01` bản ý tưởng |
| M2 | 8 | `01`, `02`, `03`, `05`, kế hoạch `04`, sàng lọc đạo đức `07` phần A |
| M3 | 12 | Cập nhật `04`, `05`; nháp `06`; phát hành `v0.5.0` |
| M4 | 15 | `06`, `07` đầy đủ, `08`, khai báo AI, sổ tuyên bố; phát hành `v1.0.0` |

Trường cần điền có dạng `[ĐIỀN Mx: ...]`, trong đó `Mx` là mốc phải hoàn thành. Mục không áp dụng ghi `Không áp dụng — <lý do>`.

Xem [CONTRIBUTING.md](CONTRIBUTING.md), [rubric](docs/RUBRIC.md) và [checklist nộp bài](docs/SUBMISSION_CHECKLIST.md).

## Chuyển dự án thành case study
Điền `reports/case_study/`, rồi chạy `make export`. Script từ chối nếu thiếu: đồng ý công bố của mọi thành viên; dữ liệu được phép phân phối lại; `make check` mốc M4 đạt toàn bộ; giảng viên duyệt. Dự án không bắt buộc trở thành case study.

Mã ghi hình và kết quả phải lấy đường dẫn từ `src/paths.py` (`FIGURES`, `REPORT`) để chạy được trong gói đã xuất.

## Giấy phép
Mã nguồn của mẫu: MIT (`LICENSE`). Biểu mẫu và tài liệu: CC BY 4.0 (`LICENSE-docs`). Chi tiết: [LICENSE_NOTES.md](LICENSE_NOTES.md).
