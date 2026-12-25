# Nhiệm vụ 01 · Codex Cloud

Docker rootless, Compose v2.40.3, Python 3.12 và boto3 1.45.8 trong venv có sẵn. Dùng .env mẫu và lệnh trong README. Đã thử kết nối localhost để chẩn đoán sau lỗi khởi động. Không có phản hồi từ MinIO.

| Lệnh | Kỳ vọng | Thực tế | Trạng thái |
|---|---|---|---|
| docker compose config --quiet | cấu hình hợp lệ | exit 0 | PASS |
| python -m compileall -q scripts | biên dịch được | exit 0 | PASS |
| docker compose up -d --wait --wait-timeout 75 | MinIO healthy | Quay trả unauthorized: access to the requested resource is not authorized | FAIL |
| python scripts/init_lab.py | tạo và đọc lại 3 CSV | Could not connect to the endpoint URL: http://127.0.0.1:9000/ | FAIL |
| init_lab.py · get_bucket_policy(data-private) | NoSuchBucketPolicy | chưa đến bước gọi API | UNKNOWN |
| init_lab.py · get_bucket_policy(data-public-write) | s3:PutObject trên arn:aws:s3:::data-public-write/* | chưa đến bước gọi API | UNKNOWN |

Lệnh `python scripts/check_lab.py`, nhập y. Mỗi cặp số là HTTP GET mẫu / PUT key mới. Không có PUT thành công để kiểm tra admin DELETE. Không có log/trace máy chủ.

| Bucket | Expected GET / PUT | Actual GET / PUT | Status |
|---|---|---|---|
| data-private | 403 / 403 | ECONNREFUSED / ECONNREFUSED | UNKNOWN |
| data-public-read | 200 / 403 | ECONNREFUSED / ECONNREFUSED | UNKNOWN |
| data-public-write | 403 / 200 | ECONNREFUSED / ECONNREFUSED | UNKNOWN |

Output thực tế (exit 1)

```text
Allow anonymous PUT and admin cleanup in local LAB? [y/N] 2026-12-25T13:42:07.591606+00:00 GET /data-private/students_fake.csv expected 403
UNKNOWN [Errno 111] Connection refused
2026-12-25T13:42:07.592952+00:00 PUT /data-private/probe-write-597805d0-d7eb-400b-bc67-afefc90151e4.txt expected 403
UNKNOWN [Errno 111] Connection refused
2026-12-25T13:42:07.593024+00:00 GET /data-public-read/students_fake.csv expected 200
UNKNOWN [Errno 111] Connection refused
2026-12-25T13:42:07.593069+00:00 PUT /data-public-read/probe-write-edc9252c-392f-4891-9d2b-3a93237efea1.txt expected 403
UNKNOWN [Errno 111] Connection refused
2026-12-25T13:42:07.593103+00:00 GET /data-public-write/students_fake.csv expected 403
UNKNOWN [Errno 111] Connection refused
2026-12-25T13:42:07.593137+00:00 PUT /data-public-write/probe-write-9ce112f9-1975-416e-a947-a5093892d027.txt expected 200
UNKNOWN [Errno 111] Connection refused
```

## Thử lại trên Cloud · 2026-12-25 13:49 UTC

Nhánh feature/lab-setup tại 03d5317 khớp origin và PR #1. Cấu hình nguồn của máy đang chạy khác phiên bản mới nhất đã xuất bản. Chính sách mạng hiện hành có quay.io trong danh sách cho phép. Không dùng tài khoản registry.

- `docker compose config --quiet` đạt. `docker compose config --images` trả về `quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z`.
- `docker compose up -d --wait --wait-timeout 75` thất bại hai lần (exit 1). Docker báo `Error response from daemon: unauthorized: access to the requested resource is not authorized`. `docker compose ps` không có container.

| Yêu cầu HTTPS tại quay.io | Kết quả quan sát |
|---|---|
| GET /v2/ | HTTP 401, Bearer challenge trỏ tới /v2/auth |
| GET /v2/minio/minio/manifests/RELEASE.2025-09-07T16-13-09Z không token | HTTP 401, scope repository:minio/minio:pull |
| GET /v2/auth?service=quay.io&scope=repository%3Aminio%2Fminio%3Apull ẩn danh | HTTP 200, token ghi name=minio/minio và actions=[] |
| GET cùng manifest kèm Bearer token vừa cấp | HTTP 401 UNAUTHORIZED |
| GET /api/v1/repository/minio/minio/tag/?specificTag=RELEASE.2025-09-07T16-13-09Z | HTTP 401 Requires authentication |

Quay không cấp quyền pull ẩn danh trong lần thử này. Không có bằng chứng lỗi DNS, TLS hoặc timeout tới registry. Chưa xác định được lý do quyền trống, sự tồn tại của tag hoặc kết nối đến các lớp image.

Dừng tại bước tải image. Khởi tạo, đọc policy, admin GET và cleanup chưa chạy. Cả sáu phép GET/PUT trong bảng trên vẫn UNKNOWN, không có mã HTTP MinIO mới. ECONNREFUSED thuộc lần trước.

### Tuấn tự kiểm thử trên laptop

Dùng thư mục mới và cổng 9000 trống. Chạy `git clone --branch feature/lab-setup --single-branch https://github.com/tranminhtuan639/BucketGuard.git` rồi `cd BucketGuard`. Làm theo [README](../README.md) trong Bash. Sau bước kiểm tra cấu hình, chạy `docker compose pull minio`. Nếu vẫn unauthorized, dừng và lưu lỗi. Nếu tải được, tiếp tục từ lệnh up, kiểm tra ba dòng admin GET PASS, NoSuchBucketPolicy và Resource của policy ghi. Chạy check_lab.py, nhập y và lưu sáu kết quả cùng admin DELETE PASS cho key PUT thành công. Dừng bằng `docker compose down`. Không gửi .env hay token.
