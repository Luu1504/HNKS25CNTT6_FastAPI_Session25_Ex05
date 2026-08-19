"""
Storage statistics, document types registry, and maintenance operations.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.stats_schemas import (
    StorageStatisticsResponse,
    DocumentTypesListResponse
)
from app.schemas.file_schemas import ActionSuccessResponse
from app.services.stats_service import StatsService
from app.services.storage_service import StorageService

router = APIRouter(prefix="/storage", tags=["Storage & Analytics"])

@router.get(
    "/statistics",
    response_model=StorageStatisticsResponse,
    summary="Thống kê file lưu trữ và tình trạng hệ thống",
    description="Trả về tổng số file, tổng dung lượng, phân bổ dung lượng theo từng loại tài liệu và trạng thái ổ đĩa."
)
def get_storage_statistics(db: Session = Depends(get_db)):
    data = StatsService.get_storage_statistics(db=db)
    return StorageStatisticsResponse(
        success=True,
        message="Lấy thống kê dung lượng lưu trữ thành công.",
        data=data
    )


@router.get(
    "/types",
    response_model=DocumentTypesListResponse,
    summary="Danh sách loại tài liệu được phép và giới hạn kích thước",
    description="Tra cứu danh mục các loại hồ sơ, định dạng extension cho phép và kích thước tối đa cho từng loại."
)
def get_document_types():
    types_list = StatsService.get_document_types_info()
    return DocumentTypesListResponse(
        success=True,
        message="Danh sách các loại tài liệu và quy định upload.",
        types=types_list
    )


@router.post(
    "/clean-temp",
    response_model=ActionSuccessResponse,
    summary="Dọn dẹp file tạm bị quá hạn (Maintenance)",
    description="Quét và xóa các file upload dở dang trong thư mục temp đã tồn tại quá thời gian quy định."
)
def clean_temporary_files(
    max_age_seconds: int = Query(1800, ge=60, description="Thời gian tồn tại tối đa của file temp tính bằng giây (mặc định: 1800s = 30 phút)")
):
    deleted_count = StorageService.cleanup_orphaned_temp_files(max_age_seconds=max_age_seconds)
    return ActionSuccessResponse(
        success=True,
        message=f"Đã dọn dẹp {deleted_count} file tạm quá hạn.",
        details={"deleted_count": deleted_count, "max_age_seconds": max_age_seconds}
    )
