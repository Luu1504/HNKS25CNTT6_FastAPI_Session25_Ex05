"""
Pydantic schemas for form input validation, file models, and query parameters.
"""
import re
from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from app.core.exceptions import ValidationException

class DocumentTypeEnum(str, Enum):
    RESUME = "resume"
    PORTFOLIO = "portfolio"
    CERTIFICATE = "certificate"
    ASSIGNMENT = "assignment"
    IDENTIFICATION = "identification"

class SubmissionFormValidator(BaseModel):
    """
    Validates and normalizes Form fields submitted along with uploaded file.
    Fields:
      1. applicant_id: (Required) e.g. 'UV-2026-001' (Normalized: stripped, uppercase)
      2. full_name: (Required) Normalized: stripped, single internal spaces, Title Cased
      3. email: (Required) Normalized: lowercase, RFC email syntax
      4. phone_number: (Optional) Normalized: digits only
      5. job_position: (Required) Normalized: stripped
      6. document_type: (Required) Enum
      7. notes: (Optional) Normalized: stripped
    """
    applicant_id: str = Field(..., description="Mã ứng viên / người dùng (VD: UV-2026-001)")
    full_name: str = Field(..., description="Họ và tên người nộp")
    email: EmailStr = Field(..., description="Địa chỉ email liên hệ hợp lệ")
    job_position: str = Field(..., description="Vị trí ứng tuyển hoặc tiêu đề hồ sơ")
    document_type: DocumentTypeEnum = Field(..., description="Loại hồ sơ nộp")
    phone_number: Optional[str] = Field(None, description="Số điện thoại liên hệ (Không bắt buộc)")
    notes: Optional[str] = Field(None, description="Ghi chú hoặc mô tả bổ sung (Không bắt buộc)")

    @field_validator("applicant_id")
    @classmethod
    def validate_applicant_id(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Mã ứng viên không được để trống hoặc chỉ chứa khoảng trắng.")
        cleaned = v.strip().upper()
        if len(cleaned) < 2 or len(cleaned) > 50:
            raise ValueError("Mã ứng viên phải có độ dài từ 2 đến 50 ký tự.")
        return cleaned

    @field_validator("full_name")
    @classmethod
    def validate_and_normalize_full_name(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Họ và tên không được để trống hoặc chỉ chứa khoảng trắng.")
        # Normalize multiple spaces and convert to Title Case
        words = [w.capitalize() for w in v.strip().split()]
        normalized = " ".join(words)
        if len(normalized) < 2 or len(normalized) > 100:
            raise ValueError("Họ và tên phải có độ dài từ 2 đến 100 ký tự.")
        return normalized

    @field_validator("email")
    @classmethod
    def validate_and_normalize_email(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Email không được để trống hoặc chỉ chứa khoảng trắng.")
        cleaned = v.strip().lower()
        # Ensure email has dot in domain part
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Email không đúng định dạng tiêu chuẩn (vd: ungvien@company.com).")
        return cleaned

    @field_validator("job_position")
    @classmethod
    def validate_job_position(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Vị trí ứng tuyển không được để trống hoặc chỉ chứa khoảng trắng.")
        cleaned = v.strip()
        if len(cleaned) < 2 or len(cleaned) > 150:
            raise ValueError("Vị trí ứng tuyển phải có độ dài từ 2 đến 150 ký tự.")
        return cleaned

    @field_validator("phone_number")
    @classmethod
    def validate_and_normalize_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        # Remove common phone formatting characters like +, -, ., space, ( )
        digits_only = re.sub(r'\D', '', cleaned)
        if len(digits_only) < 9 or len(digits_only) > 12:
            raise ValueError("Số điện thoại không hợp lệ (phải chứa từ 9 đến 12 chữ số).")
        return digits_only

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        if len(cleaned) > 1000:
            raise ValueError("Ghi chú không được vượt quá 1000 ký tự.")
        return cleaned


class FileResponseData(BaseModel):
    id: str
    applicant_id: str
    full_name: str
    email: str
    phone_number: Optional[str] = None
    job_position: str
    document_type: str
    notes: Optional[str] = None
    original_filename: str
    server_filename: str
    file_size_bytes: int
    file_size_formatted: str
    content_type: str
    file_extension: str
    checksum_sha256: str
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class FileDetailResponse(BaseModel):
    success: bool = True
    message: str = "Lấy thông tin file thành công."
    data: FileResponseData


class FileListResponse(BaseModel):
    success: bool = True
    message: str = "Lấy danh sách file thành công."
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[FileResponseData]


class UploadSuccessResponse(BaseModel):
    success: bool = True
    message: str = "Tải lên và xác thực hồ sơ thành công."
    data: FileResponseData


class ActionSuccessResponse(BaseModel):
    success: bool = True
    message: str
    details: Optional[dict] = None
