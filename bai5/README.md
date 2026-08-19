# SMART FILE SUBMISSION PORTAL (SMARTHIRE)
**Backend FastAPI Tiếp Nhận & Quản Lý Hồ Sơ Tài Liệu Thông Minh**

---

## 1. Giới thiệu Tổng quan
Hệ thống **Smart File Submission Portal (SmartHire)** là giải pháp backend chuyên nghiệp giải quyết trọn vẹn các bài toán khi tiếp nhận hồ sơ, tài liệu qua các kênh không kiểm soát (như Email):
- **Chống thất lạc & trùng tên**: Sinh định danh duy nhất (UUID/Timestamp), lưu trữ phân tầng theo thư mục logic ngày tháng và loại tài liệu.
- **Kiểm soát chặt chẽ định dạng & an ninh**: Kiểm tra nhị phân **Magic Bytes**, không tin tưởng `content-type` client gửi, chặn file thực thi giả mạo.
- **Xử lý toàn vẹn dữ liệu (Atomic Upload & Rollback)**: Tự động xóa file tạm/file đích và hủy giao dịch database nếu xảy ra bất kỳ lỗi nào trong quá trình xử lý.
- **Bảo mật**: Ngăn chặn tấn công Path Traversal (`../../`), chuẩn hóa chuỗi và làm sạch tên file trước khi ghi đĩa.

---

## 2. Cấu trúc Thư mục Dự án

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
├── tests/                       # Bộ kiểm thử tự động pytest (19 test cases)
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_upload.py
│   ├── test_validation.py
│   ├── test_rollback.py
│   ├── test_file_operations.py
│   └── test_statistics.py
├── PRODUCT_SPEC.md              # Phần A: Hồ sơ sản phẩm & đặc tả kiến trúc
├── README.md                    # Hướng dẫn chi tiết
├── requirements.txt             # Danh sách thư viện phụ thuộc
├── .gitignore                   # Cấu hình loại trừ git
├── generate_samples.py          # Script tạo file kiểm thử mẫu
└── run.py                       # CLI Launcher
```

---

## 3. Cài đặt & Chuẩn bị Môi trường

### 3.1. Yêu cầu hệ thống
- Python 3.10 trở lên (khuyên dùng Python 3.11 - 3.14).

### 3.2. Cài đặt dependencies
Mở terminal tại thư mục `bai5`:
```powershell
python -m pip install -r requirements.txt
```

### 3.3. Tạo dữ liệu mẫu (Sample Files)
Chạy script để sinh tự động các file mẫu hợp lệ và file giả lập lỗi:
```powershell
python generate_samples.py
```

---

## 4. Hướng dẫn Khởi động Ứng dụng

### Cách 1: Chạy qua script `run.py`
```powershell
python run.py
```

### Cách 2: Chạy trực tiếp qua `uvicorn`
```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Sau khi khởi động thành công:
- **Trang thông tin API:** `http://localhost:8000/`
- **Tài liệu tương tác Swagger UI:** `http://localhost:8000/docs`
- **Tài liệu ReDoc:** `http://localhost:8000/redoc`

---

## 5. Danh sách API & Hướng dẫn Thử nghiệm

### 5.1. Nộp hồ sơ & Upload File (`POST /files/upload`)

#### Thử nghiệm bằng cURL (PowerShell / Command Prompt):
```powershell
curl -X POST "http://localhost:8000/files/upload" `
  -F "file=@sample_files/sample_cv.pdf;type=application/pdf" `
  -F "applicant_id=UV-2026-001" `
  -F "full_name=  nguyen   van   a  " `
  -F "email=UngVien.A@Company.COM" `
  -F "phone_number=0987-654-321" `
  -F "job_position=Backend FastAPI Engineer" `
  -F "document_type=resume" `
  -F "notes=Ứng viên có 3 năm kinh nghiệm FastAPI."
```

#### Phản hồi thành công (201 Created):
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
    "job_position": "Backend FastAPI Engineer",
    "document_type": "resume",
    "notes": "Ứng viên có 3 năm kinh nghiệm FastAPI.",
    "original_filename": "sample_cv.pdf",
    "server_filename": "832961d7a31b_1755610000_sample_cv.pdf",
    "file_size_bytes": 356,
    "file_size_formatted": "356 B",
    "content_type": "application/pdf",
    "file_extension": ".pdf",
    "checksum_sha256": "4b68e9f548e658bc69b305f884ee2ab9c34a2e5fe608031d4512e0321c172cb2",
    "created_at": "2026-08-19T22:30:00.000000Z",
    "updated_at": "2026-08-19T22:30:00.000000Z"
  }
}
```

---

### 5.2. Lấy danh sách hồ sơ (`GET /files`)
Hỗ trợ tìm kiếm, lọc theo loại tài liệu và phân trang:
```powershell
# Lấy danh sách mặc định
curl -X GET "http://localhost:8000/files?page=1&page_size=10"

# Lọc theo loại tài liệu và từ khóa
curl -X GET "http://localhost:8000/files?document_type=resume&search=Nguyen"
```

---

### 5.3. Xem thông tin chi tiết một file (`GET /files/{file_id}`)
```powershell
curl -X GET "http://localhost:8000/files/{file_id}"
```

---

### 5.4. Tải file về máy (`GET /files/{file_id}/download`)
Tải file an toàn với đúng tên file gốc ban đầu:
```powershell
curl -X GET "http://localhost:8000/files/{file_id}/download" -o downloaded_cv.pdf
```

---

### 5.5. Xem trước file trực tiếp (`GET /files/{file_id}/preview`)
Xem inline trên trình duyệt (hỗ trợ PDF và ảnh PNG, JPG):
`http://localhost:8000/files/{file_id}/preview`

---

### 5.6. Xóa file (`DELETE /files/{file_id}`)
Xóa đồng thời file vật lý trên đĩa và xóa bản ghi metadata trong cơ sở dữ liệu:
```powershell
curl -X DELETE "http://localhost:8000/files/{file_id}"
```

---

### 5.7. Thống kê lưu trữ (`GET /storage/statistics`)
Xem tổng số file, tổng dung lượng, phân bổ theo từng loại và tình trạng ổ đĩa:
```powershell
curl -X GET "http://localhost:8000/storage/statistics"
```

---

### 5.8. Xem danh mục quy định loại tài liệu (`GET /storage/types`)
```powershell
curl -X GET "http://localhost:8000/storage/types"
```

---

## 6. Hướng dẫn Kiểm tra File Đã Lưu Thực Tế

Sau khi upload thành công, bạn có thể kiểm tra trực tiếp trên ổ đĩa:
1. Mở thư mục `bai5/storage/uploads/`.
2. Kiểm tra thư mục tương ứng theo loại tài liệu (ví dụ: `storage/uploads/resume/2026-08-19/`).
3. Tên file trên đĩa sẽ có định dạng duy nhất, ví dụ:
   `832961d7a31b_1755610000_sample_cv.pdf`
4. Kiểm tra thư mục `bai5/storage/temp/`: Thư mục này luôn sạch sẽ và **không chứa file rác** nhờ cơ chế dọn dẹp nguyên tử (Atomic Clean).

---

## 7. Kiểm tra Các Trường Hợp Ngoại Lệ (Exception Handling)

| Ca kiểm thử ngoại lệ | Thao tác thử nghiệm | Kết quả xử lý |
| :--- | :--- | :--- |
| **Thiếu trường bắt buộc** | Không truyền `applicant_id` hoặc `email` | `422 Unprocessable Content` (Báo rõ trường bị thiếu) |
| **Chuỗi toàn khoảng trắng** | Truyền `full_name="   "` | `422 Unprocessable Content` ("Họ và tên không được chỉ chứa khoảng trắng") |
| **Email không đúng định dạng** | Truyền `email="ungvien@"` | `422 Unprocessable Content` ("Email không đúng định dạng tiêu chuẩn") |
| **Loại tài liệu không tồn tại** | Truyền `document_type="invalid_type"` | `422 Unprocessable Content` |
| **File không có tên / rỗng** | Upload file `empty_file.pdf` (0 bytes) | `400 Bad Request` ("File tải lên không có dữ liệu (0 bytes)") |
| **Sai định dạng mở rộng** | Upload file `.png` cho loại `resume` (chỉ nhận pdf/docx) | `400 Bad Request` ("Định dạng đuôi file '.png' không được phép...") |
| **Giả mạo Magic Bytes** | Upload `fake_resume_as_pdf.pdf` (file PE/EXE đổi đuôi `.pdf`) | `415 Unsupported Media Type` ("Phát hiện file thực thi hoặc script độc hại giả mạo") |
| **Tấn công Path Traversal** | Truy cập `GET /files/../../../etc/passwd` | `404 Not Found` / `403 Forbidden` (Được ngăn chặn bởi Path Guard) |
| **Rollback khi sự cố DB** | Mô phỏng DB bị sập khi đang ghi | `500 Internal Server Error`, file vừa tạo tự động bị xóa, không để lại file rác |

---

## 8. Hướng dẫn Chạy Kiểm Thử Tự Động (Automated Testing)

Dự án đi kèm bộ 19 kịch bản kiểm thử toàn diện được viết bằng `pytest`:
```powershell
python -m pytest tests -v
```

Kết quả mong đợi:
```
============================= test session starts =============================
tests/test_file_operations.py::test_file_lifecycle_flow PASSED           [  5%]
tests/test_file_operations.py::test_get_non_existent_file PASSED         [ 10%]
tests/test_file_operations.py::test_download_non_existent_file PASSED    [ 15%]
tests/test_rollback.py::test_rollback_on_mime_validation_failure PASSED  [ 21%]
tests/test_rollback.py::test_rollback_on_database_commit_failure PASSED  [ 26%]
tests/test_statistics.py::test_get_storage_statistics PASSED             [ 31%]
tests/test_statistics.py::test_get_document_types PASSED                 [ 36%]
tests/test_statistics.py::test_clean_temporary_files PASSED              [ 42%]
tests/test_upload.py::test_upload_valid_resume_pdf PASSED                [ 47%]
tests/test_upload.py::test_upload_valid_portfolio_zip PASSED             [ 52%]
tests/test_upload.py::test_upload_valid_certificate_png PASSED           [ 57%]
tests/test_upload.py::test_upload_multidot_filename PASSED               [ 63%]
tests/test_validation.py::test_missing_required_form_fields PASSED       [ 68%]
tests/test_validation.py::test_whitespace_only_form_fields PASSED        [ 73%]
tests/test_validation.py::test_invalid_email_format PASSED               [ 78%]
tests/test_validation.py::test_invalid_document_type PASSED              [ 84%]
tests/test_validation.py::test_empty_file_rejected PASSED                [ 89%]
tests/test_validation.py::test_invalid_file_extension_for_document_type PASSED [ 94%]
tests/test_validation.py::test_magic_bytes_spoofing_rejected PASSED      [100%]

======================= 19 passed in 0.36s ========================
```
