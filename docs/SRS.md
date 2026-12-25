# ĐẶC TẢ YÊU CẦU PHẦN MỀM (SRS)
## Đề tài 26: Phát hiện và khắc phục cấu hình lưu trữ đám mây công khai ngoài ý muốn

| Thông tin | Nội dung |
|---|---|
| Tên hệ thống | Cloud Storage Security Scanner (CSSS) |
| Học phần | An ninh mạng |
| Phiên bản | 1.2.2 — MVP |
| Ngày cập nhật | 25/12/2026 |
| Môi trường | MinIO, LAB cục bộ |

## 1. Giới thiệu

### 1.1. Bối cảnh và mục tiêu

Cấu hình sai quyền truy cập lưu trữ đám mây có thể dẫn đến việc đọc, ghi hoặc liệt kê dữ liệu trái phép, ảnh hưởng đến tính bảo mật, toàn vẹn và sẵn sàng (CIA).

CSSS là công cụ dòng lệnh mô phỏng quy trình phát hiện, kiểm chứng và khắc phục quyền truy cập công khai ngoài ý muốn trên object storage. Người sử dụng là quản trị viên LAB.

### 1.2. Phạm vi

| Trong phạm vi | Ngoài phạm vi |
|---|---|
| MinIO cục bộ, ba bucket, dữ liệu giả | AWS/Azure/GCP thật, Multi-Cloud |
| Phân tích bucket policy đơn giản và probe ẩn danh | Đánh giá IAM tổng quát, ACL, URL ký sẵn, policy phức tạp |
| Dry-run, sao lưu và sửa có xác nhận | Khắc phục tự động không xác nhận, rollback tự động |
| Log, audit log/trace MinIO, quét lại thủ công để phát hiện thay đổi cấu hình, JSON/CSV và minh chứng trước/sau | Web Dashboard, database, AI, quét định kỳ tự động, cảnh báo tự động |

### 1.3. Thuật ngữ

| Thuật ngữ | Ý nghĩa |
|---|---|
| Bucket / Object | Vùng chứa và đối tượng (tệp) trong object storage |
| Bucket policy | Chính sách JSON quy định quyền truy cập |
| Principal | Chủ thể được áp dụng chính sách |
| Probe | Phép thử truy cập thực tế |
| Dry-run | Xem trước hành động mà không áp dụng thay đổi |

## 2. Kiến trúc và môi trường LAB

### 2.1. Công nghệ

- Docker Compose và MinIO: môi trường lưu trữ mô phỏng.
- Python 3 và boto3: công cụ đọc/sửa policy.
- HTTP client không kèm credential: probe ẩn danh.
- JSON, CSV và log cục bộ: báo cáo và minh chứng.

Không cần frontend, backend API hoặc cơ sở dữ liệu riêng.

```mermaid
flowchart LR
    A[Admin / Python CLI] -->|API S3 có xác thực| B[MinIO LAB]
    A --> C[Probe ẩn danh]
    C -->|HTTP không credential| B
    A --> D[JSON / CSV / Log]
    B --> E[Log hoặc trace MinIO]
```

Sơ đồ Mermaid được dùng trong tài liệu Markdown; khi xuất báo cáo Word/PDF, vẽ lại bằng draw.io hoặc chèn hình sơ đồ đã render.

### 2.2. Ba bucket thử nghiệm

MinIO chỉ chạy cục bộ tại localhost. Cả ba bucket được xác định có ý định truy cập riêng tư; hai cấu hình công khai được tạo có chủ ý để mô phỏng lỗi.

| Bucket | Cấu hình ban đầu | Kỳ vọng |
|---|---|---|
| data-private | Không cấp quyền ẩn danh | PRIVATE |
| data-public-read | Cho phép GetObject ẩn danh | PUBLIC – Read |
| data-public-write | Cho phép PutObject ẩn danh | PUBLIC – Write |

Mỗi bucket có object mẫu `students_fake.csv` chứa dữ liệu giả để kiểm thử GET. Probe PUT dùng object mới có tên dạng `probe-write-<uuid>.txt` để tránh ghi đè; admin dọn object kiểm thử sau khi hoàn tất. Chỉ dùng ba bucket LAB này để kiểm thử và khắc phục.

### 2.3. Luồng thực hiện

1. Dựng MinIO, tạo bucket và dữ liệu mẫu.
2. Quét policy để phát hiện dấu hiệu quyền công khai.
3. Probe ẩn danh để kiểm chứng; bật audit log hoặc trace MinIO để ghi nhận các request.
4. Xem dry-run, sao lưu và xác nhận khắc phục.
5. Quét/probe lại, đối chiếu trạng thái trước và sau.
6. Mô phỏng thay đổi cấu hình (drift) trên một bucket LAB, quét lại và phát hiện thay đổi.
7. Xuất báo cáo và lưu minh chứng.

## 3. Yêu cầu chức năng

| ID | Chức năng | Tiêu chí chấp nhận |
|---|---|---|
| FR-01 | Kết nối MinIO và liệt kê bucket | Nhận diện đủ ba bucket LAB; thông báo nếu kết nối thất bại |
| FR-02 | Phân tích bucket policy | Nhận diện quyền công khai Read/Write/List trong policy đơn giản; policy không hỗ trợ hoặc lỗi đọc phải ghi UNKNOWN và lý do |
| FR-03 | Probe truy cập ẩn danh | Kiểm tra GET object mẫu và PUT object kiểm thử mới khi được xác nhận; ghi phản hồi và kết quả theo từng quyền; không dùng credential admin cho probe |
| FR-04 | Dry-run, sao lưu và khắc phục | Hiển thị hành động dự kiến; nếu quản trị viên xác nhận y/n và sao lưu thành công thì gỡ policy công khai của bucket LAB được chỉ định; không tự động sửa policy lạ hoặc có quyền hợp lệ khác |
| FR-05 | Xác minh sau khắc phục | Lặp lại scan và probe liên quan; quyền ẩn danh đã gỡ bị từ chối, truy cập admin hợp lệ vẫn hoạt động |
| FR-06 | Log, giám sát và báo cáo | Ghi thời gian, bucket, thao tác, kết quả; bật audit log hoặc `mc admin trace` của MinIO trong lúc probe và khắc phục, lưu lại để chứng minh request ẩn danh thành công trước khi sửa và bị từ chối sau khi sửa; xuất JSON/CSV và bảng so sánh trước/sau |
| FR-07 | Phát hiện thay đổi cấu hình (drift) | Sau khi khắc phục, đổi thủ công một bucket LAB về trạng thái công khai; chạy lại scan/probe và so sánh với kết quả trước đó; báo cáo chỉ ra bucket, quyền thay đổi và thời điểm phát hiện; chạy thủ công, không cần quét định kỳ; khôi phục bucket sau thử nghiệm |

### 3.1. Quy tắc phân loại

- Read: GetObject; Write: PutObject; List: ListBucket.
- Scanner chỉ cần nhận diện các Allow statement đơn giản có Principal wildcard công khai và Resource phù hợp; Action có thể là chuỗi hoặc mảng.
- Nếu gặp Condition, Deny, wildcard phức tạp, quyền ngoài phạm vi hoặc policy chưa hỗ trợ, ghi UNKNOWN và bỏ qua khắc phục tự động nếu không thể đánh giá chắc chắn. Không xây dựng bộ đánh giá IAM đầy đủ.
- Kết quả phân tích policy và probe phải được ghi riêng. Quyền List được nhận diện qua policy; không bắt buộc tạo bucket hoặc kịch bản probe List riêng.

| Trạng thái | Ý nghĩa |
|---|---|
| PUBLIC | Có quyền ẩn danh được probe xác nhận thành công |
| PRIVATE | Không phát hiện quyền công khai trong phạm vi kiểm tra cấu hình và probe áp dụng |
| UNKNOWN | Có dấu hiệu chưa kiểm chứng, policy lạ, thiếu dữ liệu hoặc lỗi kiểm tra; ghi kèm lý do |

Chỉ ghi không có policy khi API xác nhận đúng trường hợp policy không tồn tại. Không được coi mọi lỗi đọc policy là PRIVATE. Một probe GET không chứng minh được quyền PUT; chỉ kết luận trong phạm vi thao tác đã kiểm tra.

Mức rủi ro minh họa với dữ liệu giả: Write = High, Read/List = Medium; không phát hiện = OK; chưa đủ bằng chứng = UNKNOWN (chưa xác định mức rủi ro). Đây là phân loại nội bộ LAB, không phải điểm CVSS.

### 3.2. Nguyên tắc an toàn khi khắc phục

Dry-run không thay đổi cấu hình. Sau xác nhận, chương trình lưu policy gốc rồi mới gỡ policy mẫu chỉ cấp quyền công khai ngoài ý muốn. Nếu không sao lưu được hoặc policy chứa quyền hợp lệ khác, dừng và báo xử lý thủ công. Không cần rollback tự động; giữ bản sao để khôi phục LAB thủ công.

Probe ghi chỉ tạo object kiểm thử có tên mới, không ghi đè dữ liệu sẵn có. Sau thử nghiệm, dùng tài khoản quản trị LAB để dọn object — không giả định quyền PutObject ẩn danh bao gồm quyền DeleteObject.

## 4. Yêu cầu phi chức năng

| ID | Yêu cầu |
|---|---|
| NFR-01 | Chỉ cho phép endpoint localhost cố định và ba bucket LAB đã định nghĩa; không công bố dịch vụ ra Internet hoặc quét tài nguyên bên ngoài |
| NFR-02 | Chỉ dùng dữ liệu giả; credential lấy từ biến môi trường hoặc .env nằm trong .gitignore; không ghi secret vào log hay báo cáo |
| NFR-03 | Mặc định quét không thay đổi cấu hình; probe ghi và khắc phục phải có xác nhận; sao lưu policy trước khi sửa |
| NFR-04 | Có timeout, ghi nguyên nhân lỗi; không kết luận private hoặc khắc phục thành công khi thiếu bằng chứng; tiếp tục quét bucket còn lại nếu có thể |
| NFR-05 | Có Docker Compose, hướng dẫn sử dụng, log và minh chứng để tái lập kịch bản LAB |

## 5. Giao diện và kết quả

CLI dự kiến:

| Lệnh | Mục đích |
|---|---|
| scan | Phân tích policy và kiểm tra ẩn danh chỉ đọc; probe ghi cần xác nhận riêng |
| fix --dry-run | Xem thay đổi dự kiến cho bucket chỉ định |
| fix --apply | Xác nhận, sao lưu, sửa, quét và probe lại |
| report | Xuất báo cáo JSON/CSV, so sánh trước/sau và phát hiện thay đổi giữa hai lần quét |

Tên lệnh là đặc tả dự kiến, chưa phải chương trình đã triển khai.

Kết quả tối thiểu: thời gian, tên bucket, quyền phát hiện, kết quả policy, kết quả probe, trạng thái, mức rủi ro, lý do/đề xuất xử lý. Khi khắc phục, bổ sung hành động, vị trí backup và trước/sau.

## 6. Kiểm thử và nghiệm thu

| ID | Kịch bản | Kết quả mong đợi |
|---|---|---|
| TC-01 | Quét ba bucket và phân loại | Nhận diện đúng private, public read, public write; ghi rõ đâu là dấu hiệu từ policy và đâu là kết quả probe |
| TC-02 | Probe ẩn danh trước sửa | GET private bị từ chối; GET public-read thành công nhưng PUT ẩn danh vào public-read bị từ chối; PUT object thử nghiệm public-write thành công; có phản hồi/log tương ứng |
| TC-03 | Dry-run hoặc không xác nhận sửa | Policy không thay đổi |
| TC-04 | Khắc phục hai bucket public | Có backup; phép GET/PUT ẩn danh tương ứng sau sửa bị từ chối; admin vẫn truy cập được; log/trace MinIO ghi nhận request ẩn danh bị từ chối; báo cáo JSON/CSV và bảng trước/sau nhất quán |
| TC-05 | Lỗi đọc policy hoặc policy chưa hỗ trợ | Ghi UNKNOWN và lý do; không báo PRIVATE hay tự động sửa |
| TC-06 | Mô phỏng drift: đổi lại một bucket đã sửa sang công khai rồi quét lại | Báo cáo so sánh phát hiện đúng bucket và quyền bị thay đổi; log/trace ghi nhận; bucket được khôi phục sau thử nghiệm |

**Nghiệm thu MVP:** hoàn thành FR-01 đến FR-07, NFR-01 đến NFR-05 và chứng minh sáu ca kiểm thử đạt bằng dữ liệu thực tế. Ghi rõ FAIL/UNKNOWN khi test chưa đạt; không tạo minh chứng giả.

### Minh chứng cần lưu

- E01: sơ đồ, danh sách bucket và output scanner trước khắc phục.
- E02: phản hồi probe và log hoặc trace MinIO trước khắc phục.
- E03: dry-run, backup, kết quả scan/probe và log/trace MinIO sau khắc phục.
- E04: log lỗi kiểm tra, báo cáo JSON/CSV và bảng so sánh trước/sau.
- E05: kết quả quét sau khi mô phỏng drift và báo cáo so sánh phát hiện thay đổi.

Dùng một thư mục evidence/ và có thể gộp nhiều minh chứng trong cùng tệp hoặc ảnh có chú thích.

## 7. Bàn giao, kế hoạch và giới hạn

### Sản phẩm bàn giao

- Mã nguồn Python, docker-compose.yml, .env.example và README.
- Sơ đồ kiến trúc, báo cáo đồ án và thư mục evidence/.
- Kết quả kiểm thử, log, bảng so sánh trước/sau.

Nội dung lý thuyết dự kiến của báo cáo: IaaS/PaaS/SaaS, trách nhiệm chia sẻ, IAM, lưu trữ cloud, lỗi cấu hình, logging/monitoring và rủi ro còn lại. Phần giám sát nêu thêm hướng mở rộng (quét định kỳ, cảnh báo tự động) như một phần của rủi ro còn lại.

### Kế hoạch

| Giai đoạn | Kết quả |
|---|---|
| 1. Dựng LAB | MinIO, ba bucket và dữ liệu giả |
| 2. Viết scanner/probe | Phát hiện và kiểm chứng công khai |
| 3. Khắc phục, kiểm thử | Dry-run, backup, sửa, log/trace, mô phỏng drift và kết quả trước/sau |
| 4. Báo cáo, demo | Minh chứng và kết luận |

### Kiểm tra kỹ thuật khi dựng LAB

- Xác nhận mã lỗi thực tế mà MinIO trả về khi gọi `get_bucket_policy` trên bucket không có policy (dự kiến `NoSuchBucketPolicy`), rồi dùng kết quả thực nghiệm để phân biệt với lỗi xác thực hoặc kết nối.
- Kiểm tra policy PUT của bucket LAB `data-public-write` có Resource cấp quyền ở cấp object (ví dụ `arn:aws:s3:::data-public-write/*`), không chỉ ở cấp bucket; xác nhận bằng probe PUT với object thử nghiệm mới.

Hai kiểm tra này nằm trong giai đoạn dựng LAB và các ca TC hiện có, không làm phát sinh yêu cầu chức năng hoặc ca kiểm thử riêng.

### Giới hạn

MinIO là môi trường mô phỏng S3-compatible, không đại diện đầy đủ cho AWS hay dịch vụ cloud khác. Scanner chỉ phát hiện các cấu hình policy trong phạm vi LAB; probe phản ánh hành vi tại thời điểm và tài nguyên được kiểm thử. Không bảo đảm phát hiện mọi hình thức công khai hoặc thay đổi cấu hình trong tương lai. Giám sát chỉ ở mức thủ công (audit log và quét lại theo yêu cầu); không có quét định kỳ hay cảnh báo tự động.
