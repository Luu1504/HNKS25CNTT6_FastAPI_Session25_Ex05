# HỒ SƠ THIẾT KẾ SẢN PHẨM: SMART FILE SUBMISSION PORTAL
**Hệ Thống Tiếp Nhận & Quản Lý Hồ Sơ Tuyển Dụng Thông Minh (SmartHire)**

---

## 1. Tên sản phẩm & Định vị
- **Tên sản phẩm:** Smart File Submission Portal (SmartHire Portal).
- **Phạm vi nghiệp vụ lựa chọn:** **Cổng nộp và quản lý hồ sơ tuyển dụng ứng viên (Recruitment & Candidate Submission Portal)**.
- **Mục tiêu:** Cung cấp giải pháp Backend API chuẩn hóa, an toàn và tối ưu giúp tổ chức tự động hóa quy trình tiếp nhận hồ sơ, tài liệu ứng viên; ngăn chặn triệt để file rác, file lỗi, file trùng tên, và các rủi ro an ninh tệp tin giả mạo.

---

## 2. Phân tích Vấn đề Khách hàng & Bối cảnh

### 2.1. Vấn đề mở của việc nhận file qua Email truyền thống
| STT | Khó khăn khi dùng Email | Hậu quả | Giải pháp kỹ thuật của SmartHire |
| :--- | :--- | :--- | :--- |
| 1 | **File bị thất lạc** | Email rơi vào Spam, bị trôi, dung lượng hộp thư đầy làm mất hồ sơ. | Lưu trữ tập trung trên hệ thống file phân cấp kết hợp cơ sở dữ liệu SQLite/SQLAlchemy. |
| 2 | **File trùng tên** | Hàng chục ứng viên cùng gửi `CV.pdf`, ghi đè làm mất dữ liệu người khác. | Thuật toán sinh tên máy chủ duy nhất: `{uuid4}_{timestamp}_{sanitized_name}.{ext}`. |
| 3 | **Gửi sai định dạng / Giả mạo** | Ứng viên gửi file `.exe`, `.sh` đổi đuôi thành `.pdf` gây nguy cơ mã độc. | Kiểm tra nhị phân **Magic Bytes (File Signature Sniffing)**, không tin tưởng `content-type` client gửi. |
| 4 | **Không phân loại hồ sơ** | Không biết file là CV, Portfolio, CCCD hay Bằng cấp. | Bắt buộc chọn `document_type` Enum có quy tắc định dạng và giới hạn riêng biệt. |
| 5 | **Không kiểm soát kích thước** | File hàng trăm MB làm nghẽn băng thông và tràn đĩa server. | Giới hạn dung lượng theo từng loại (5MB - 30MB) và streaming ngắt ngay khi vượt ngưỡng. |
| 6 | **Không có cách tra cứu / tải lại** | HR phải lục từng email, mất nhiều thời gian tìm kiếm. | Bộ REST API tra cứu (`/files`), tìm kiếm theo từ khóa, lọc theo loại, phân trang và tải file an toàn (`/download`). |
| 7 | **Server có nhiều file rác** | File upload dở dang vẫn nằm lại trên đĩa gây đầy dung lượng. | Cơ chế **Staging Temp Folder** và tự động quét dọn file tạm mồ côi. |
| 8 | **Ghi nhận dữ liệu khi lưu file lỗi** | File lưu đĩa thất bại nhưng database vẫn tạo bản ghi (hoặc ngược lại). | Cơ chế **Atomic Upload & Rollback Engine**: Rollback DB và xóa ngay file vật lý nếu có bất kỳ lỗi nào. |

---

## 3. Nhóm người dùng (User Personas)
1. **Ứng viên (Candidate / Applicant):**
   - Nộp thông tin cá nhân (Mã ứng viên, Họ tên, Email, Số điện thoại, Vị trí tuyển dụng).
   - Đính kèm file tài liệu (CV, Portfolio, Bằng cấp, Bài test kỹ thuật, CCCD).
   - Nhận thông báo lỗi chi tiết, rõ ràng bằng tiếng Việt nếu gửi sai quy định.
2. **Bộ phận Tuyển dụng / Quản trị viên (HR / Admin):**
   - Tra cứu danh sách hồ sơ theo vị trí, loại tài liệu, mã ứng viên, ngày nộp.
   - Xem chi tiết metadata, checksum SHA-256 để xác thực tính toàn vẹn file.
   - Tải file gốc về máy hoặc xem trước trực tiếp trên trình duyệt.
   - Xóa hồ sơ không còn hiệu lực.
   - Theo dõi thống kê dung lượng lưu trữ, phân bổ dữ liệu và dung lượng ổ cứng.

---

## 4. Danh sách Chức năng Hệ thống

### Nhóm 1. Tiếp nhận & Chuẩn hóa Form dữ liệu
- Tiếp nhận 7 trường thông tin:
  1. `applicant_id` (*Bắt buộc*): Mã ứng viên (Tự động chuyển in hoa, cắt khoảng trắng, VD: `UV-2026-001`).
  2. `full_name` (*Bắt buộc*): Họ và tên (Tự động chuẩn hóa viết hoa chữ cái đầu - Title Case, xóa khoảng trắng thừa).
  3. `email` (*Bắt buộc*): Địa chỉ email (Tự động chuyển chữ thường, kiểm tra cú pháp chuẩn RFC).
  4. `job_position` (*Bắt buộc*): Vị trí ứng tuyển (Cắt khoảng trắng, kiểm tra độ dài 2-150 ký tự).
  5. `document_type` (*Bắt buộc*): Loại tài liệu thuộc danh mục cho phép.
  6. `phone_number` (*Tùy chọn*): Số điện thoại (Tự động lọc chỉ giữ chữ số, kiểm tra độ dài 9-12 số).
  7. `notes` (*Tùy chọn*): Ghi chú bổ sung (Giới hạn tối đa 1000 ký tự).
- Chặn toàn bộ chuỗi chỉ chứa khoảng trắng rỗng (`"   "`).

### Nhóm 2. Upload & Kiểm tra File An toàn
- Hỗ trợ 5 loại tài liệu với quy tắc riêng biệt:
  - `resume`: Cho phép `.pdf, .docx, .doc`, tối đa 10 MB.
  - `portfolio`: Cho phép `.pdf, .zip, .rar`, tối đa 25 MB.
  - `certificate`: Cho phép `.pdf, .png, .jpg, .jpeg`, tối đa 10 MB.
  - `assignment`: Cho phép `.zip, .pdf, .docx`, tối đa 30 MB.
  - `identification`: Cho phép `.jpg, .jpeg, .png, .pdf`, tối đa 5 MB.
- Chặn file rỗng (0 bytes).
- Xử lý tên file có nhiều dấu chấm (VD: `my.cv.final.v2.pdf` -> trích xuất chính xác phần mở rộng `.pdf` và làm sạch phần thân).
- Xử lý tên file chứa ký tự đặc biệt, dấu cách, tiếng Việt có dấu -> chuyển sang ASCII an toàn.
- Kiểm tra chữ ký nhị phân (Magic Bytes) độc lập với `content_type` của client. Chặn file thực thi (`.exe`, `.dll`, `.sh`, `.php`) giả dạng tài liệu.

### Nhóm 3. Quản lý Lưu trữ & Metadata
- Tự động tạo cây thư mục logic: `storage/uploads/{document_type}/{YYYY-MM-DD}/`.
- Sinh tên file trên server duy nhất đảm bảo không bao giờ bị ghi đè.
- Lưu trữ toàn bộ metadata: Tên file gốc, tên file server, đường dẫn tương đối, kích thước (bytes & định dạng), mã băm SHA-256, loại MIME, thời gian upload.
- Ngăn chặn tấn công **Path Traversal** (`../../`).

### Nhóm 4. Quản lý Hồ sơ & Thống kê
- API xem chi tiết thông tin file (`GET /files/{file_id}`).
- API tải file về máy với tên gốc (`GET /files/{file_id}/download`).
- API xem trước trực tiếp trên trình duyệt (`GET /files/{file_id}/preview`).
- API xóa file an toàn (`DELETE /files/{file_id}`).
- API tra cứu danh sách có phân trang và bộ lọc (`GET /files`).
- API thống kê dung lượng (`GET /storage/statistics`).
- API tra cứu danh mục quy định (`GET /storage/types`).
- API dọn dẹp file tạm quá hạn (`POST /storage/clean-temp`).

---

## 5. Quy tắc Nghiệp vụ (Business Rules)

```
+------------------+------------------------------+------------------+-----------------------------+
| Document Type    | Tên hiển thị                 | Max File Size    | Định dạng mở rộng cho phép  |
+------------------+------------------------------+------------------+-----------------------------+
| resume           | CV / Sơ yếu lý lịch          | 10 MB            | .pdf, .docx, .doc           |
| portfolio        | Hồ sơ dự án / Portfolio      | 25 MB            | .pdf, .zip, .rar            |
| certificate      | Chứng chỉ / Bằng cấp         | 10 MB            | .pdf, .png, .jpg, .jpeg     |
| assignment       | Bài làm / Test kỹ thuật      | 30 MB            | .zip, .pdf, .docx           |
| identification   | Giấy tờ tùy thân (CCCD)      | 5 MB             | .jpg, .jpeg, .png, .pdf     |
+------------------+------------------------------+------------------+-----------------------------+
```

---

## 6. Danh sách API Chi tiết (API Specifications)

### 6.1. `POST /files/upload` - Nộp form và upload file
- **Content-Type:** `multipart/form-data`
- **Form Fields:**
  - `file`: File nhị phân (UploadFile)
  - `applicant_id`: string (bắt buộc)
  - `full_name`: string (bắt buộc)
  - `email`: string (bắt buộc)
  - `job_position`: string (bắt buộc)
  - `document_type`: string (bắt buộc, enum)
  - `phone_number`: string (tùy chọn)
  - `notes`: string (tùy chọn)
- **Response Success (201 Created):**
```json
{
  "success": true,
  "message": "Hồ sơ và file đã được tiếp nhận, xác thực và lưu trữ an toàn.",
  "data": {
    "id": "e7b003a2-0941-456a-93f8-5807960ea584",
    "applicant_id": "UV-2026-001",
    "full_name": "Nguyen Van A",
    "email": "ungvien.a@company.com",
    "phone_number": "0987654321",
    "job_position": "Senior Backend FastAPI Developer",
    "document_type": "resume",
    "notes": "3 năm kinh nghiệm Python FastAPI.",
    "original_filename": "sample_cv.pdf",
    "server_filename": "832961d7a31b_1755610000_sample_cv.pdf",
    "file_size_bytes": 1048576,
    "file_size_formatted": "1.00 MB",
    "content_type": "application/pdf",
    "file_extension": ".pdf",
    "checksum_sha256": "3a4b5c6d...64_chars",
    "created_at": "2026-08-19T22:30:00.000000Z",
    "updated_at": "2026-08-19T22:30:00.000000Z"
  }
}
```

### 6.2. `GET /files` - Tra cứu danh sách hồ sơ
- **Query Params:** `page` (int, default=1), `page_size` (int, default=20), `document_type` (string), `applicant_id` (string), `search` (string), `date_from` (ISO), `date_to` (ISO).
- **Response (200 OK):**
```json
{
  "success": true,
  "message": "Lấy danh sách file thành công.",
  "total": 1,
  "page": 1,
  "page_size": 20,
  "total_pages": 1,
  "items": [
    {
      "id": "e7b003a2-0941-456a-93f8-5807960ea584",
      "applicant_id": "UV-2026-001",
      "full_name": "Nguyen Van A",
      "email": "ungvien.a@company.com",
      "job_position": "Senior Backend FastAPI Developer",
      "document_type": "resume",
      "original_filename": "sample_cv.pdf",
      "file_size_formatted": "1.00 MB",
      "content_type": "application/pdf",
      "created_at": "2026-08-19T22:30:00.000000Z"
    }
  ]
}
```

### 6.3. `GET /files/{file_id}` - Xem thông tin chi tiết file
- **Response (200 OK):** Trả về toàn bộ trường dữ liệu của `FileResponseData`.
- **Response (404 Not Found):** Nếu không tồn tại `file_id`.

### 6.4. `GET /files/{file_id}/download` - Tải file về máy
- **Response (200 OK):** Trả về file nhị phân kèm header:
  `Content-Disposition: attachment; filename*=UTF-8''sample_cv.pdf`

### 6.5. `GET /files/{file_id}/preview` - Xem trước file trực tiếp
- **Response (200 OK):** Trả về file kèm header:
  `Content-Disposition: inline; filename*=UTF-8''sample_cv.pdf`

### 6.6. `DELETE /files/{file_id}` - Xóa file
- **Response (200 OK):**
```json
{
  "success": true,
  "message": "Đã xóa thành công file có ID: e7b003a2-0941-456a-93f8-5807960ea584.",
  "details": { "file_id": "e7b003a2-0941-456a-93f8-5807960ea584" }
}
```

### 6.7. `GET /storage/statistics` - Thống kê lưu trữ
- **Response (200 OK):**
```json
{
  "success": true,
  "message": "Lấy thống kê dung lượng lưu trữ thành công.",
  "data": {
    "total_files": 10,
    "total_size_bytes": 15728640,
    "total_size_formatted": "15.00 MB",
    "temp_files_count": 0,
    "temp_files_size_bytes": 0,
    "temp_files_size_formatted": "0 B",
    "categories": [
      {
        "document_type": "resume",
        "label": "CV / Sơ yếu lý lịch",
        "file_count": 6,
        "total_size_bytes": 6291456,
        "total_size_formatted": "6.00 MB",
        "percentage_of_total_size": 40.0
      }
    ],
    "disk_info": {
      "total_bytes": 512000000000,
      "free_bytes": 350000000000,
      "used_bytes": 162000000000,
      "total_formatted": "476.84 GB",
      "free_formatted": "325.96 GB",
      "used_formatted": "150.88 GB",
      "used_percent": 31.64
    }
  }
}
```

---

## 7. Thiết kế Cấu trúc Thư mục

### 7.1. Cấu trúc Source Code
```
bai5/
├── app/
│   ├── __init__.py
│   ├── main.py                  # Khởi tạo FastAPI, Routers, Exception Handlers, CORS
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py            # Cấu hình hệ thống, đường dẫn, quy tắc định dạng & size
│   │   ├── exceptions.py        # Các lớp ngoại lệ tùy biến & chuẩn hóa JSON Error
│   │   ├── security.py          # Làm sạch tên file, chống Path Traversal, sinh ID duy nhất
│   │   └── validator.py         # Kiểm tra Magic Bytes nhị phân, phát hiện mã độc giả mạo
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # Kết nối SQLite, session generator (get_db), init_db
│   │   └── models.py            # SubmittedFile ORM Model
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── file_schemas.py      # Pydantic Schemas validate Form & Serialization
│   │   └── stats_schemas.py     # Pydantic Schemas thống kê dung lượng
│   ├── services/
│   │   ├── __init__.py
│   │   ├── storage_service.py   # Thao tác vật lý ổ đĩa, đường dẫn an toàn, xóa file
│   │   ├── file_service.py      # Pipeline Upload nguyên tử, Rollback, Download, Xóa
│   │   └── stats_service.py     # Tính toán tổng hợp số liệu thống kê
│   └── routers/
│       ├── __init__.py
│       ├── files.py             # Router cho các API nộp, xem, tải, xóa file
│       └── storage.py           # Router cho API thống kê và cấu hình
├── data/                        # Chứa SQLite database (tự động tạo)
│   └── smart_portal.db
├── sample_files/                # Bộ file mẫu hợp lệ và file kiểm thử ngoại lệ
│   ├── sample_cv.pdf
│   ├── sample_certificate.png
│   ├── sample_portfolio.zip
│   ├── sample_assignment.docx
│   ├── fake_resume_as_pdf.pdf   # Giả mạo PDF bằng binary MZ thực thi
│   └── empty_file.pdf           # File rỗng 0 bytes
├── storage/                     # Cây thư mục lưu trữ vật lý
│   ├── temp/                    # Thư mục tạm (Staging) trong quá trình stream & kiểm tra
│   └── uploads/                 # Thư mục chính thức được phân loại theo loại & ngày
│       ├── resume/
│       │   └── 2026-08-19/
│       ├── portfolio/
│       ├── certificate/
│       ├── assignment/
│       └── identification/
├── tests/                       # Bộ kiểm thử tự động pytest
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_upload.py
│   ├── test_validation.py
│   ├── test_rollback.py
│   ├── test_file_operations.py
│   └── test_statistics.py
├── PRODUCT_SPEC.md              # Hồ sơ sản phẩm & đặc tả kiến trúc
├── README.md                    # Hướng dẫn cài đặt, chạy, upload thử & kiểm tra file
├── requirements.txt             # Danh sách thư viện phụ thuộc
├── .gitignore                   # Cấu hình loại trừ git
├── generate_samples.py          # Script tạo file kiểm thử mẫu
└── run.py                       # CLI Launcher
```

---

## 8. Sơ đồ Kiến trúc Hệ thống (Architecture Diagram)

```mermaid
graph TD
    Client["Client (Ứng viên / HR / Swagger UI)"]
    
    subgraph FastAPI_Application ["FastAPI Backend (bai5/app)"]
        RouterFiles["Files Router (/files/*)"]
        RouterStorage["Storage Router (/storage/*)"]
        
        subgraph Core_Layer ["Core Engine"]
            Validator["Validator (Magic Bytes Sniffer)"]
            Security["Security (Sanitizer & Path Guard)"]
            Config["Config (Document Rules & Limits)"]
            Exceptions["Exception Handlers (JSON Error Format)"]
        end
        
        subgraph Service_Layer ["Service Layer"]
            FileService["FileService (Upload Pipeline & Rollback)"]
            StorageService["StorageService (Disk I/O & Safe Path)"]
            StatsService["StatsService (Aggregation & Disk Stats)"]
        end
        
        subgraph Data_Layer ["Data Layer"]
            DB_Session["SQLAlchemy ORM (get_db)"]
            ModelFile["SubmittedFile Model"]
        end
    end
    
    subgraph Storage_Engine ["Physical Storage (bai5/storage)"]
        TempDir["storage/temp/ (Staging)"]
        UploadsDir["storage/uploads/{type}/{date}/ (Permanent)"]
    end
    
    Database[(SQLite Database: data/smart_portal.db)]
    
    Client -->|HTTP Request| RouterFiles
    Client -->|HTTP Request| RouterStorage
    
    RouterFiles --> FileService
    RouterStorage --> StatsService
    
    FileService --> Validator
    FileService --> Security
    FileService --> StorageService
    FileService --> DB_Session
    
    StorageService --> TempDir
    StorageService --> UploadsDir
    
    DB_Session --> Database
```

---

## 9. Sơ đồ Luồng Xử lý Upload Nguyên tử (Upload Pipeline Flow)

```mermaid
sequenceDiagram
    autonumber
    actor User as Ứng viên / Client
    participant Router as Files Router
    participant Service as FileService
    participant Validator as Magic Bytes Validator
    participant Storage as StorageService
    participant DB as SQLite DB

    User->>Router: POST /files/upload (Form 7 trường + File)
    Router->>Service: Validate Form (Pydantic: chuẩn hóa tên, email, doc_type)
    alt Form không hợp lệ
        Service-->>User: 422 Unprocessable Content (JSON Error)
    end
    
    Service->>Storage: Tạo file tạm tại storage/temp/{temp_id}.upload
    loop Ghi Stream từng chunk 64KB
        Service->>Storage: Ghi chunk & kiểm tra dung lượng tối đa & Hash SHA-256
        alt Dung lượng vượt giới hạn
            Service->>Storage: Xóa ngay file tạm
            Service-->>User: 413 Payload Too Large
        end
    end

    alt File rỗng (0 bytes)
        Service->>Storage: Xóa file tạm
        Service-->>User: 400 Bad Request (EMPTY_FILE)
    end

    Service->>Validator: Kiểm tra Magic Bytes trên file tạm
    alt Magic Bytes không khớp / Mã độc PE/MZ
        Service->>Storage: Xóa file tạm
        Service-->>User: 415 Unsupported Media Type / 400 Bad Request
    end

    Service->>Storage: Di chuyển từ storage/temp sang storage/uploads/{type}/{date}/{server_name}
    Service->>DB: Lưu bản ghi SubmittedFile (Transaction)
    
    alt Lỗi ghi Database
        DB-->>Service: DB Exception
        Service->>Storage: [ROLLBACK] Xóa file vừa chuyển ở storage/uploads
        Service->>DB: Rollback Transaction
        Service-->>User: 500 Internal Server Error (STORAGE_ERROR)
    else Thành công
        DB-->>Service: Commit thành công
        Service-->>User: 201 Created (Kèm toàn bộ Metadata)
    end
```

---

## 10. Sơ đồ Luồng Rollback (Rollback Workflow)

```mermaid
graph TD
    Start([Bắt đầu Upload]) --> ValidateForm{Xác thực Form}
    ValidateForm -- Không hợp lệ --> ErrForm[Trả về lỗi 422 - Không tạo file]
    
    ValidateForm -- Hợp lệ --> CreateTemp[Tạo file tạm tại storage/temp/]
    CreateTemp --> StreamWrite[Stream file & Tính SHA-256]
    
    StreamWrite --> CheckSize{Dung lượng > MaxSize?}
    CheckSize -- Có --> Rollback1[XÓA FILE TẠM TRONG TEMP/] --> Err413[Trả về lỗi 413 File Too Large]
    
    CheckSize -- Không --> CheckEmpty{Dung lượng == 0?}
    CheckEmpty -- Có --> Rollback2[XÓA FILE TẠM TRONG TEMP/] --> Err400[Trả về lỗi 400 Empty File]
    
    CheckEmpty -- Không --> CheckMagic{Kiểm tra Magic Bytes}
    CheckMagic -- Sai định dạng/Mã độc --> Rollback3[XÓA FILE TẠM TRONG TEMP/] --> Err415[Trả về lỗi 415 Mime Mismatch]
    
    CheckMagic -- Hợp lệ --> MoveFile[Di chuyển sang storage/uploads/{type}/{date}/]
    MoveFile --> SaveDB{Lưu Metadata vào DB}
    
    SaveDB -- Lỗi DB --> Rollback4[XÓA FILE ĐÍCH TRONG UPLOADS/ & ROLLBACK DB] --> Err500[Trả về lỗi 500 Storage Error]
    
    SaveDB -- Thành công --> CommitDB[Commit Transaction DB] --> Success([201 Created: Thành công hoàn toàn])
```

---

## 11. Sơ đồ Luồng Tải File (Download) & Xóa File (Delete)

### 11.1. Luồng Tải file (`GET /files/{file_id}/download`)
```mermaid
sequenceDiagram
    actor Client
    participant Router as Files Router
    participant Service as FileService
    participant Security as Path Guard
    participant Storage as Physical Storage
    participant DB as SQLite DB

    Client->>Router: GET /files/{file_id}/download
    Router->>Service: get_file_for_download(file_id)
    Service->>DB: Truy vấn file_id (is_deleted == False)
    alt Không tìm thấy trong DB
        DB-->>Service: None
        Service-->>Client: 404 Not Found (FILE_NOT_FOUND)
    end

    Service->>Security: validate_safe_path(storage_path, STORAGE_DIR)
    alt Phát hiện Path Traversal
        Security-->>Client: 403 Forbidden (PATH_TRAVERSAL_DETECTED)
    end

    Service->>Storage: Kiểm tra file vật lý tồn tại
    alt File vật lý bị mất
        Storage-->>Client: 404 Not Found
    end

    Service-->>Client: Trả về FileResponse kèm header Content-Disposition (filename gốc)
```

### 11.2. Luồng Xóa file (`DELETE /files/{file_id}`)
```mermaid
sequenceDiagram
    actor Client
    participant Router as Files Router
    participant Service as FileService
    participant Storage as Physical Storage
    participant DB as SQLite DB

    Client->>Router: DELETE /files/{file_id}
    Router->>Service: delete_file(file_id)
    Service->>DB: Tìm bản ghi
    alt Không tồn tại
        Service-->>Client: 404 Not Found
    end
    Service->>Storage: Xóa file vật lý trên đĩa
    Service->>DB: Xóa bản ghi trong Database
    DB-->>Service: Commit thành công
    Service-->>Client: 200 OK (Xóa thành công)
```
