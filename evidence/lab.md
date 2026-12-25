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
