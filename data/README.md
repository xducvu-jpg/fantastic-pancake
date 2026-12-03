# Dữ liệu

- `raw/`: dữ liệu thô, **không** đưa vào Git.
- `scripts/`: script tải hoặc sinh dữ liệu, tên bắt đầu bằng số thứ tự.
- `processed/`: dữ liệu đã làm sạch, được phép chia sẻ.
- `data_dictionary.csv`: mô tả mọi cột của mọi tệp CSV trong `processed/`.
- `manifest.yml`: nguồn và giấy phép từng tệp.

Dữ liệu có thoả thuận truy cập (ví dụ MIMIC, nhiều bộ trên PhysioNet) hoặc nhận diện được: chỉ commit script và manifest.
