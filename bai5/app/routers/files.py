"""
File management endpoints: upload, listing, details, download, preview, and deletion.
"""
from datetime import datetime
from typing import Optional
from urllib.parse import quote
from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, status
from fastapi.responses import FileResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.exceptions import ValidationException
from app.schemas.file_schemas import (
    SubmissionFormValidator,
    FileDetailResponse,
    FileListResponse,
    UploadSuccessResponse,
    ActionSuccessResponse,
    FileResponseData
)
from app.services.file_service import FileService

router = APIRouter(prefix="/files", tags=["Files & Submissions"])

@router.post(
    "/upload",
    response_model=UploadSuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Nộp form hồ sơ và upload file",
    description="Nhận thông tin Form ứng viên và file đính kèm, thực hiện kiểm tra an ninh, magic bytes và lưu trữ an toàn."
)
async def upload_file(
    file: UploadFile = File(..., description="File tài liệu tải lên"),
    applicant_id: str = Form(..., description="Mã ứng viên (bắt buộc, ví dụ: UV-2026-001)"),
    full_name: str = Form(..., description="Họ và tên người nộp (bắt buộc)"),
    email: str = Form(..., description="Địa chỉ email liên hệ (bắt buộc)"),
    job_position: str = Form(..., description="Vị trí ứng tuyển / Tiêu đề hồ sơ (bắt buộc)"),
    document_type: str = Form(..., description="Loại hồ sơ (bắt buộc: resume, portfolio, certificate, assignment, identification)"),
    phone_number: Optional[str] = Form(None, description="Số điện thoại (không bắt buộc)"),
    notes: Optional[str] = Form(None, description="Ghi chú / Mô tả (không bắt buộc)"),
    db: Session = Depends(get_db)
):
    # Step 1: Validate & normalize Form data via Pydantic
    try:
        validated_form = SubmissionFormValidator(
            applicant_id=applicant_id,
            full_name=full_name,
            email=email,
            job_position=job_position,
            document_type=document_type,
            phone_number=phone_number,
            notes=notes
        )
    except ValidationError as e:
        errors = []
        for err in e.errors():
            field = " -> ".join([str(loc) for loc in err.get("loc", [])])
            errors.append({"field": field, "message": err.get("msg")})
        raise ValidationException(
            message="Dữ liệu Form không hợp lệ hoặc không đúng định dạng.",
            details={"errors": errors}
        )

    # Step 2: Run atomic upload pipeline with rollback
    created_file = await FileService.upload_and_process_file(
        form_data=validated_form,
        upload_file=file,
        db=db
    )

    return UploadSuccessResponse(
        success=True,
        message="Hồ sơ và file đã được tiếp nhận, xác thực và lưu trữ an toàn.",
        data=FileResponseData.model_validate(created_file)
    )


@router.get(
    "",
    response_model=FileListResponse,
    summary="Lấy danh sách hồ sơ / file",
    description="Tra cứu danh sách file đã nộp với tính năng tìm kiếm, lọc theo loại tài liệu, mã ứng viên và phân trang."
)
def list_files(
    page: int = Query(1, ge=1, description="Số trang (bắt đầu từ 1)"),
    page_size: int = Query(20, ge=1, le=100, description="Số lượng bản ghi mỗi trang"),
    document_type: Optional[str] = Query(None, description="Lọc theo loại tài liệu"),
    applicant_id: Optional[str] = Query(None, description="Lọc theo mã ứng viên"),
    search: Optional[str] = Query(None, description="Tìm kiếm theo họ tên, email, vị trí, tên file"),
    date_from: Optional[datetime] = Query(None, description="Từ ngày (ISO format)"),
    date_to: Optional[datetime] = Query(None, description="Đến ngày (ISO format)"),
    db: Session = Depends(get_db)
):
    total, items = FileService.list_files(
        db=db,
        page=page,
        page_size=page_size,
        document_type=document_type,
        applicant_id=applicant_id,
        search=search,
        date_from=date_from,
        date_to=date_to
    )

    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return FileListResponse(
        success=True,
        message="Lấy danh sách file thành công.",
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        items=[FileResponseData.model_validate(item) for item in items]
    )


@router.get(
    "/{file_id}",
    response_model=FileDetailResponse,
    summary="Xem thông tin chi tiết một file",
    description="Lấy toàn bộ thông tin metadata của file dựa trên file_id."
)
def get_file_detail(
    file_id: str,
    db: Session = Depends(get_db)
):
    file_record = FileService.get_file_by_id(file_id=file_id, db=db)
    return FileDetailResponse(
        success=True,
        message="Lấy thông tin file thành công.",
        data=FileResponseData.model_validate(file_record)
    )


@router.get(
    "/{file_id}/download",
    summary="Tải file về máy",
    description="Tải xuống file an toàn với tên file gốc và tiêu đề Content-Disposition phù hợp."
)
def download_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    abs_path, original_filename, content_type = FileService.get_file_for_download(file_id=file_id, db=db)
    
    # Safe encoding for filename in Content-Disposition
    safe_filename = quote(original_filename)

    return FileResponse(
        path=str(abs_path),
        media_type=content_type or "application/octet-stream",
        filename=original_filename,
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{safe_filename}"
        }
    )


@router.get(
    "/{file_id}/preview",
    summary="Xem trước file trực tiếp trên trình duyệt",
    description="Xem nội dung file (hỗ trợ tốt cho PDF, PNG, JPG) với chế độ hiển thị inline."
)
def preview_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    abs_path, original_filename, content_type = FileService.get_file_for_download(file_id=file_id, db=db)
    
    safe_filename = quote(original_filename)

    return FileResponse(
        path=str(abs_path),
        media_type=content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f"inline; filename*=UTF-8''{safe_filename}"
        }
    )


@router.delete(
    "/{file_id}",
    response_model=ActionSuccessResponse,
    summary="Xóa file",
    description="Xóa file vật lý khỏi hệ thống lưu trữ và xóa bản ghi metadata trong cơ sở dữ liệu."
)
def delete_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    FileService.delete_file(file_id=file_id, db=db, hard_delete=True)
    return ActionSuccessResponse(
        success=True,
        message=f"Đã xóa thành công file có ID: {file_id}.",
        details={"file_id": file_id}
    )
