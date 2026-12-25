# BucketGuard · LAB MinIO

Nhiệm vụ 01 theo [SRS 1.2.2](docs/SRS.md). Chỉ chạy trên máy LAB riêng, cổng 9000 trống. Không chuyển tiếp cổng. Hai bucket cố ý cấp quyền ẩn danh cho người dùng cục bộ. Chỉ dùng dữ liệu và tài khoản giả.

## Dựng LAB

Dùng Bash, Python 3.10+ và Docker Compose v2 có hỗ trợ --wait. Chạy từ thư mục gốc, dừng nếu bất kỳ bước nào lỗi.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
set -a
source .env
set +a
docker compose config --quiet
docker compose up -d --wait --wait-timeout 75
python scripts/init_lab.py
```

MinIO chỉ công bố API tại http://127.0.0.1:9000. Script tạo bucket mới, tải cùng tệp [students_fake.csv](data/students_fake.csv) và đặt policy cấp object. Với bucket đã tồn tại, script chỉ đối chiếu policy và nội dung qua admin GET. Nếu sai khác, kiểm tra volume trước khi tiếp tục. Với data-private, chỉ NoSuchBucketPolicy được chấp nhận là không có policy.

## Kiểm tra quyền

Sau khi khởi tạo thành công, chạy trong cùng shell.

```bash
python scripts/check_lab.py
```

Nhập **y** để thử cả PUT, mặc định chỉ GET. HTTP ẩn danh không dùng credential, proxy hay redirect. GET thành công phải khớp dữ liệu mẫu, 403 phải có AccessDenied. Mỗi PUT dùng probe-write-<uuid>.txt mới. Admin xóa object khi nhận phản hồi PUT thành công. Nếu mất kết nối giữa chừng hoặc xóa thất bại, kiểm tra và dọn thủ công đúng key đã in. Xem [kỳ vọng và kết quả Cloud](evidence/lab.md).

Dừng bằng `docker compose down`. Volume vẫn giữ dữ liệu và policy. Chỉ dùng `docker compose down -v` khi muốn xóa toàn bộ dữ liệu LAB để tạo lại.
