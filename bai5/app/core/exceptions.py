"""
Custom exceptions and global error response handlers.
"""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

class PortalBaseException(Exception):
    """Base exception for portal application."""
    def __init__(
        self,
        message: str,
        error_code: str = "SYSTEM_ERROR",
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}

class ValidationException(PortalBaseException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details
        )

class InvalidDocumentTypeException(PortalBaseException):
    def __init__(self, document_type: str, allowed_types: list):
        super().__init__(
            message=f"Loại tài liệu '{document_type}' không tồn tại hoặc không được hỗ trợ.",
            error_code="INVALID_DOCUMENT_TYPE",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"provided_type": document_type, "allowed_types": allowed_types}
        )

class UnnamedFileException(PortalBaseException):
    def __init__(self, message: str = "Tên file không được để trống."):
        super().__init__(
            message=message,
            error_code="UNNAMED_FILE",
            status_code=status.HTTP_400_BAD_REQUEST
        )

class EmptyFileException(PortalBaseException):
    def __init__(self, message: str = "File tải lên bị rỗng (0 bytes)."):
        super().__init__(
            message=message,
            error_code="EMPTY_FILE",
            status_code=status.HTTP_400_BAD_REQUEST
        )

class FileTooLargeException(PortalBaseException):
    def __init__(self, size_bytes: int, max_bytes: int, max_label: str):
        super().__init__(
            message=f"Kích thước file ({round(size_bytes / (1024*1024), 2)} MB) vượt quá giới hạn cho phép ({max_label}).",
            error_code="FILE_TOO_LARGE",
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            details={"file_size_bytes": size_bytes, "max_allowed_bytes": max_bytes, "max_label": max_label}
        )

class InvalidFileExtensionException(PortalBaseException):
    def __init__(self, extension: str, allowed_extensions: list, document_type: str):
        super().__init__(
            message=f"Định dạng đuôi file '{extension}' không được phép cho loại tài liệu '{document_type}'.",
            error_code="INVALID_FILE_EXTENSION",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"extension": extension, "document_type": document_type, "allowed_extensions": allowed_extensions}
        )

class MimeMismatchException(PortalBaseException):
    def __init__(self, detected_mime: str, expected_mimes: list, message: Optional[str] = None):
        super().__init__(
            message=message or f"Nội dung nhị phân thực tế của file ({detected_mime}) không khớp với định dạng được phép.",
            error_code="MIME_TYPE_MISMATCH",
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            details={"detected_mime": detected_mime, "allowed_mimes": expected_mimes}
        )

class FileNotFoundException(PortalBaseException):
    def __init__(self, file_id: str):
        super().__init__(
            message=f"Không tìm thấy file với mã '{file_id}'.",
            error_code="FILE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
            details={"file_id": file_id}
        )

class PathTraversalException(PortalBaseException):
    def __init__(self, message: str = "Phát hiện hành vi truy cập trái phép ngoài thư mục lưu trữ cho phép."):
        super().__init__(
            message=message,
            error_code="PATH_TRAVERSAL_DETECTED",
            status_code=status.HTTP_403_FORBIDDEN
        )

class StorageException(PortalBaseException):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            error_code="STORAGE_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details=details
        )


def make_error_response(
    status_code: int,
    error_code: str,
    message: str,
    details: Optional[Dict[str, Any]] = None
) -> JSONResponse:
    """Helper to build standardized JSON error response."""
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error_code": error_code,
            "message": message,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    )


async def portal_exception_handler(request: Request, exc: PortalBaseException) -> JSONResponse:
    return make_error_response(
        status_code=exc.status_code,
        error_code=exc.error_code,
        message=exc.message,
        details=exc.details
    )


async def request_validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for err in exc.errors():
        field = " -> ".join([str(loc) for loc in err.get("loc", []) if loc != "body"])
        msg = err.get("msg", "Dữ liệu không hợp lệ")
        errors.append({"field": field or "form_data", "message": msg, "type": err.get("type")})
    
    return make_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_code="VALIDATION_ERROR",
        message="Dữ liệu form không hợp lệ hoặc thiếu các trường bắt buộc.",
        details={"validation_errors": errors}
    )


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return make_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code="INTERNAL_SERVER_ERROR",
        message=f"Đã xảy ra lỗi máy chủ nội bộ: {str(exc)}",
        details={"type": exc.__class__.__name__}
    )
