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

## Cloud mới · 2026-12-25 13:51 UTC (đồng hồ máy Cloud)

Sau fetch, `feature/lab-setup` tại `0a892bd40186f4d80817fa2892f89dfb470ae9a8`. Phiên bản nguồn trùng bản mới nhất đã xuất bản (`cecfgver_6b2e73dffaec8197b588101132cd3e0e`). Danh sách cho phép có quay.io.

`docker compose --env-file .env.example config --quiet` đạt. Lệnh config --images trả đúng image dưới đây. Cả hai lần pull đều thoát với mã 1.

```text
$ docker pull quay.io/minio/minio:RELEASE.2025-09-07T16-13-09Z
Error response from daemon: unauthorized: access to the requested resource is not authorized
```

Kết quả GET tại https://quay.io/v2/ theo thứ tự, chỉ ghi trường access của token ẩn danh.

```text
minio/minio/manifests/RELEASE.2025-09-07T16-13-09Z 401 Bearer realm="https://quay.io/v2/auth",service="quay.io",scope="repository:minio/minio:pull"
auth?service=quay.io&scope=repository%3Aminio%2Fminio%3Apull 200 None
[{'type': 'repository', 'name': 'minio/minio', 'actions': []}]
minio/minio/manifests/RELEASE.2025-09-07T16-13-09Z 401 Bearer realm="https://quay.io/v2/auth",service="quay.io",scope="repository:minio/minio:pull"
[{'code': 'UNAUTHORIZED', 'detail': {}, 'message': 'access to the requested resource is not authorized'}]
```

Manifest vẫn trả 401 khi gửi Bearer token vừa cấp. Chưa xác định nguyên nhân quyền trống hay tag có tồn tại. Compose ps không có container. Dừng trước khi chạy init_lab.py và check_lab.py. Chưa kiểm chứng policy, admin GET, cleanup hoặc trace.

| Bucket | GET kỳ vọng | GET thực tế | PUT kỳ vọng | PUT thực tế |
|---|---|---|---|---|
| data-private | 403 | UNKNOWN (chưa chạy) | 403 | UNKNOWN (chưa chạy) |
| data-public-read | 200 | UNKNOWN (chưa chạy) | 403 | UNKNOWN (chưa chạy) |
| data-public-write | 403 | UNKNOWN (chưa chạy) | 200 | UNKNOWN (chưa chạy) |

## Build từ nguồn · Cloud 2026-12-25 13:57 UTC

Preflight bắt đầu 13:57:12 UTC trên feature/lab-setup sạch, HEAD và FETCH_HEAD cùng a0486d7. Kiểm tra dependency lúc 13:57:52 UTC. Không chạy compiler hoặc Docker build nên không có thời gian hay exit code build.

| Kiểm tra | Kết quả |
|---|---|
| df -h và df -ih | /workspace và / trên overlay 7,9 GiB, còn 7,5 GiB và khoảng 512K inode. Không cộng hai đường dẫn. |
| Docker Compose v2.40.3 | Docker root /home/dockerd/.local/share/docker. df trực tiếp báo Permission denied cả khi kiểm tra ngoài sandbox. /home trên overlay gốc, không thấy mount riêng dưới /home/dockerd. docker system df ghi 0 B cho image, container, volume và build cache. |
| Quota và timeout | Không có lệnh quota. ulimit -t và -f đều unlimited. Không thấy thời hạn phiên trong Cloud status. Chưa xác minh quota riêng của Docker hoặc thời gian phiên còn lại. |
| CPU và RAM | nproc 3, cpu.max 200000 100000 (2 CPU), memory.max 8589934592 (8 GiB), memory.current 83714048 byte, không swap. |
| Toolchain | go version trả “Go: Unknown option: version”. /usr/bin/go --help ghi “Go - Local two-player Go on a 13x13 board.” Không tìm thấy Go compiler trong PATH, /usr hoặc /opt. |
| Mạng | git ls-remote đọc được tag. GitHub API xác nhận SHA commit và release. Đọc được go.mod tại SHA. proxy.golang.org trả HTTP 200 cho danh sách phiên bản MinIO và github.com/minio/minio-go/v7/@v/v7.0.91.mod. Chưa kiểm tra toàn bộ archive, checksum và toolchain. |

Chọn [RELEASE.2025-10-15T17-29-55Z](https://github.com/minio/minio/releases/tag/RELEASE.2025-10-15T17-29-55Z) vì upstream công bố sửa [GHSA-jjjj-jwhf-8rgr](https://github.com/minio/minio/security/advisories/GHSA-jjjj-jwhf-8rgr). [go.mod](https://github.com/minio/minio/blob/9e49d5e7a648f00e26f2246f4dc28e6b07f8c84a/go.mod) ghi go 1.24.0, toolchain go1.24.8.

```text
$ git ls-remote --tags https://github.com/minio/minio.git 'RELEASE.2025-10*'
9e49d5e7a648f00e26f2246f4dc28e6b07f8c84a    refs/tags/RELEASE.2025-10-15T17-29-55Z
```

Ước lượng cho build mới trên 2 CPU, chưa đo thực tế: 15–40 phút, tối đa dự trù 1 GiB cho nguồn và Go, 3 GiB cho module nén và giải nén (259 dòng khớp mẫu phiên bản), 4 GiB cho cache và file tạm, 1 GiB cho binary và Docker. Chọn timeout 45 phút, giới hạn tăng 9 GiB, giữ trống 2 GiB. Cần khoảng 11 GiB trống theo dự toán này. Cloud còn 7,5 GiB nên dừng trước khi tải toolchain hoặc build. Đây là ngân sách dự phòng, chưa đo mức tối thiểu.

| Bucket | GET kỳ vọng | GET thực tế | PUT kỳ vọng | PUT thực tế |
|---|---|---|---|---|
| data-private | 403 | chưa chạy | 403 | chưa chạy |
| data-public-read | 200 | chưa chạy | 403 | chưa chạy |
| data-public-write | 403 | chưa chạy | 200 | chưa chạy |

Chưa có MinIO nên init, đối chiếu policy, admin GET, check_lab.py và admin DELETE đều chưa chạy, không có exit status hoặc trace.

### Tự build trên laptop Linux x86-64 (chưa chạy end-to-end)

Dùng máy LAB riêng, thư mục clone mới trên nhánh feature/lab-setup, cổng 9000 trống, Docker Compose v2, curl, GNU timeout và [Go chính thức](https://go.dev/dl/) hỗ trợ go.mod trên. Kiểm tra dung lượng workspace, Go cache và Docker trước. Làm theo README đến hết docker compose config --quiet, giữ nguyên shell Bash và chỉ dùng .env mẫu. Chạy khối sau từ gốc repo. Image scratch chỉ chứa binary, nên dùng curl từ host thay cho mc. Dùng tên dự án Compose mới để tách volume.

```bash
(
set -eu
work=$(mktemp -d)
tag=RELEASE.2025-10-15T17-29-55Z
sha=9e49d5e7a648f00e26f2246f4dc28e6b07f8c84a
timeout 5m git clone --depth 1 --branch "$tag" https://github.com/minio/minio.git "$work/src"
test "$(git -C "$work/src" rev-parse HEAD)" = "$sha"
mkdir "$work/image"
(cd "$work/src" && CGO_ENABLED=0 GOMAXPROCS=2 timeout -k 30s 45m go build -mod=readonly -p 2 -o "$work/image/minio" .)
printf 'FROM scratch\nCOPY minio /minio\nENTRYPOINT ["/minio"]\n' > "$work/image/Dockerfile"
timeout 5m docker build -t bucketguard-minio:9e49d5e "$work/image"
cat > "$work/local.yaml" <<'YAML'
services:
  minio:
    image: bucketguard-minio:9e49d5e
    pull_policy: never
    healthcheck:
      test: ["NONE"]
YAML
export COMPOSE_PROJECT_NAME="bucketguard-local-$$"
export COMPOSE_FILE="$PWD/docker-compose.yml:$work/local.yaml"
docker compose config --quiet
trap 'docker compose down' EXIT
docker compose up -d --pull never
curl --noproxy '*' -fsS --retry 25 --retry-delay 2 --retry-connrefused --max-time 3 http://127.0.0.1:9000/minio/health/ready
python scripts/init_lab.py
python scripts/check_lab.py
)
echo "exit=$?"
```

Nhập y khi được hỏi. Lưu log và kiểm tra ba admin GET, NoSuchBucketPolicy cho private, GetObject và PutObject đúng bucket, sáu mã HTTP và admin DELETE cho từng PUT thành công. Nếu có lỗi, giữ log và kiểm tra key còn sót. Compose down giữ volume. Không chia sẻ .env hoặc token.

Cloud kiểm tra hướng dẫn bằng bash -n và docker compose config --format json (exit 0). Cấu hình hợp nhất dùng bucketguard-minio:9e49d5e, pull_policy never, healthcheck NONE, 127.0.0.1:9000. Chưa chạy image.
