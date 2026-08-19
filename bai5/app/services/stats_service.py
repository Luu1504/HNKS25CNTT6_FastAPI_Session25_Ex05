"""
Storage statistics calculation and system reporting service.
"""
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.config import settings
from app.db.models import SubmittedFile
from app.services.storage_service import StorageService
from app.schemas.stats_schemas import (
    StorageStatisticsData,
    CategoryStatItem,
    DiskSpaceInfo,
    DocumentTypeRuleInfo
)

class StatsService:
    """Computes aggregated metrics and storage utilization data."""

    @classmethod
    def get_storage_statistics(cls, db: Session) -> StorageStatisticsData:
        """Aggregates all file submission data and disk metrics."""
        # 1. Overall counts and sizes from DB
        stats_query = db.query(
            SubmittedFile.document_type,
            func.count(SubmittedFile.id).label("file_count"),
            func.sum(SubmittedFile.file_size_bytes).label("total_bytes")
        ).filter(
            SubmittedFile.is_deleted == False
        ).group_by(
            SubmittedFile.document_type
        ).all()

        total_files = 0
        total_size_bytes = 0
        category_map: Dict[str, dict] = {}

        for doc_type, count, size in stats_query:
            count_val = int(count or 0)
            size_val = int(size or 0)
            total_files += count_val
            total_size_bytes += size_val
            category_map[doc_type] = {
                "count": count_val,
                "size_bytes": size_val
            }

        # 2. Build Category items including zero-count configured categories
        category_items: List[CategoryStatItem] = []
        for doc_type, conf in settings.DOCUMENT_RULES.items():
            cat_data = category_map.get(doc_type, {"count": 0, "size_bytes": 0})
            c_count = cat_data["count"]
            c_bytes = cat_data["size_bytes"]
            pct = round((c_bytes / total_size_bytes) * 100, 2) if total_size_bytes > 0 else 0.0

            category_items.append(
                CategoryStatItem(
                    document_type=doc_type,
                    label=conf["label"],
                    file_count=c_count,
                    total_size_bytes=c_bytes,
                    total_size_formatted=StorageService.format_size(c_bytes),
                    percentage_of_total_size=pct
                )
            )

        # 3. Disk & Temp files statistics
        disk_raw = StorageService.get_disk_statistics()
        disk_info = DiskSpaceInfo(
            total_bytes=disk_raw["total_bytes"],
            free_bytes=disk_raw["free_bytes"],
            used_bytes=disk_raw["used_bytes"],
            total_formatted=disk_raw["total_formatted"],
            free_formatted=disk_raw["free_formatted"],
            used_formatted=disk_raw["used_formatted"],
            used_percent=disk_raw["used_percent"]
        )

        return StorageStatisticsData(
            total_files=total_files,
            total_size_bytes=total_size_bytes,
            total_size_formatted=StorageService.format_size(total_size_bytes),
            temp_files_count=disk_raw["temp_files_count"],
            temp_files_size_bytes=disk_raw["temp_files_size_bytes"],
            temp_files_size_formatted=disk_raw["temp_files_size_formatted"],
            categories=category_items,
            disk_info=disk_info
        )

    @classmethod
    def get_document_types_info(cls) -> List[DocumentTypeRuleInfo]:
        """Returns list of allowed document types and rules."""
        result = []
        for doc_type, conf in settings.DOCUMENT_RULES.items():
            result.append(
                DocumentTypeRuleInfo(
                    document_type=doc_type,
                    label=conf["label"],
                    description=conf["description"],
                    allowed_extensions=conf["allowed_extensions"],
                    max_size_bytes=conf["max_size_bytes"],
                    max_size_label=conf["max_size_label"]
                )
            )
        return result
