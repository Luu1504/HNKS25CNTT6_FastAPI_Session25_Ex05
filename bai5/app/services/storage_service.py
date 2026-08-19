"""
Physical storage service managing directories, file movements, path safety, and disk cleanup.
"""
import os
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple, Dict, Any, List

from app.core.config import settings
from app.core.security import validate_safe_path
from app.core.exceptions import StorageException, PathTraversalException

class StorageService:
    """Handles all low-level filesystem operations safely."""

    @staticmethod
    def format_size(size_bytes: int) -> str:
        """Formats byte count to human-readable string."""
        if size_bytes == 0:
            return "0 B"
        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size_bytes)
        unit_idx = 0
        while size >= 1024.0 and unit_idx < len(units) - 1:
            size /= 1024.0
            unit_idx += 1
        return f"{size:.2f} {units[unit_idx]}" if unit_idx > 0 else f"{int(size)} B"

    @classmethod
    def ensure_directories(cls):
        """Creates storage root, temp, and default category folders."""
        settings.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        settings.UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
        for doc_type in settings.DOCUMENT_RULES.keys():
            (settings.UPLOADS_DIR / doc_type).mkdir(parents=True, exist_ok=True)

    @classmethod
    def create_temp_file_path(cls) -> Tuple[str, Path]:
        """
        Creates a new unique temp file path in storage/temp/.
        Returns (temp_id, absolute_path).
        """
        cls.ensure_directories()
        temp_id = f"tmp_{uuid.uuid4().hex}_{int(time.time()*1000)}"
        temp_file_path = settings.TEMP_DIR / f"{temp_id}.upload"
        return temp_id, temp_file_path

    @classmethod
    def remove_file_safely(cls, file_path: Path) -> bool:
        """Deletes a file if it exists, without throwing unhandled exceptions."""
        try:
            if file_path and file_path.exists() and file_path.is_file():
                file_path.unlink()
                return True
        except Exception:
            pass
        return False

    @classmethod
    def move_to_permanent_storage(
        cls,
        temp_path: Path,
        document_type: str,
        server_filename: str
    ) -> Tuple[Path, str]:
        """
        Moves a verified file from storage/temp to storage/uploads/{document_type}/{YYYY-MM-DD}/
        Returns: (absolute_target_path, relative_storage_path)
        """
        cls.ensure_directories()
        date_folder = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        target_dir = settings.UPLOADS_DIR / document_type / date_folder
        target_dir.mkdir(parents=True, exist_ok=True)

        target_file_path = target_dir / server_filename
        
        # Guard against traversal
        safe_target = validate_safe_path(target_file_path, settings.STORAGE_DIR)

        try:
            # Move file atomically
            shutil.move(str(temp_path), str(safe_target))
            # Compute relative path from STORAGE_DIR (using forward slashes for portability)
            rel_path = safe_target.relative_to(settings.STORAGE_DIR).as_posix()
            return safe_target, rel_path
        except Exception as e:
            cls.remove_file_safely(temp_path)
            cls.remove_file_safely(safe_target)
            raise StorageException(f"Không thể di chuyển file vào thư mục lưu trữ chính thức: {str(e)}")

    @classmethod
    def resolve_file_path(cls, relative_storage_path: str) -> Path:
        """
        Resolves a relative storage path to absolute Path with strict path traversal checking.
        """
        if not relative_storage_path:
            raise StorageException("Đường dẫn lưu trữ rỗng.")
            
        candidate_path = settings.STORAGE_DIR / relative_storage_path
        return validate_safe_path(candidate_path, settings.STORAGE_DIR)

    @classmethod
    def cleanup_orphaned_temp_files(cls, max_age_seconds: int = 1800) -> int:
        """Deletes any temporary files older than max_age_seconds (default 30 mins)."""
        cls.ensure_directories()
        now = time.time()
        deleted_count = 0
        try:
            for item in settings.TEMP_DIR.iterdir():
                if item.is_file():
                    age = now - item.stat().st_mtime
                    if age > max_age_seconds:
                        if cls.remove_file_safely(item):
                            deleted_count += 1
        except Exception:
            pass
        return deleted_count

    @classmethod
    def get_disk_statistics(cls) -> Dict[str, Any]:
        """Calculates storage folder and drive statistics."""
        cls.ensure_directories()
        total_b, used_b, free_b = shutil.disk_usage(str(settings.STORAGE_DIR))
        used_pct = round((used_b / total_b) * 100, 2) if total_b > 0 else 0.0

        # Count temp files
        temp_files_count = 0
        temp_files_size = 0
        if settings.TEMP_DIR.exists():
            for item in settings.TEMP_DIR.iterdir():
                if item.is_file():
                    temp_files_count += 1
                    try:
                        temp_files_size += item.stat().st_size
                    except Exception:
                        pass

        return {
            "total_bytes": total_b,
            "free_bytes": free_b,
            "used_bytes": used_b,
            "total_formatted": cls.format_size(total_b),
            "free_formatted": cls.format_size(free_b),
            "used_formatted": cls.format_size(used_b),
            "used_percent": used_pct,
            "temp_files_count": temp_files_count,
            "temp_files_size_bytes": temp_files_size,
            "temp_files_size_formatted": cls.format_size(temp_files_size),
        }
