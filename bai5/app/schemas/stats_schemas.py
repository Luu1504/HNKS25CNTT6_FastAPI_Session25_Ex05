"""
Pydantic schemas for storage statistics and server health analytics.
"""
from typing import Dict, List, Optional
from pydantic import BaseModel

class CategoryStatItem(BaseModel):
    document_type: str
    label: str
    file_count: int
    total_size_bytes: int
    total_size_formatted: str
    percentage_of_total_size: float

class DiskSpaceInfo(BaseModel):
    total_bytes: int
    free_bytes: int
    used_bytes: int
    total_formatted: str
    free_formatted: str
    used_formatted: str
    used_percent: float

class StorageStatisticsData(BaseModel):
    total_files: int
    total_size_bytes: int
    total_size_formatted: str
    temp_files_count: int
    temp_files_size_bytes: int
    temp_files_size_formatted: str
    categories: List[CategoryStatItem]
    disk_info: DiskSpaceInfo

class StorageStatisticsResponse(BaseModel):
    success: bool = True
    message: str = "Lấy thống kê dung lượng lưu trữ thành công."
    data: StorageStatisticsData

class DocumentTypeRuleInfo(BaseModel):
    document_type: str
    label: str
    description: str
    allowed_extensions: List[str]
    max_size_bytes: int
    max_size_label: str

class DocumentTypesListResponse(BaseModel):
    success: bool = True
    message: str = "Danh sách các loại tài liệu và quy định upload."
    types: List[DocumentTypeRuleInfo]
