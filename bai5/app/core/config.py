"""
Configuration settings for Smart File Submission Portal.
"""
from pathlib import Path
from typing import Dict, List, Set
from pydantic_settings import BaseSettings

# Root directory of bai5
BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    APP_NAME: str = "Smart File Submission Portal (SmartHire)"
    APP_VERSION: str = "1.0.0"
    APP_DESCRIPTION: str = "Cổng tiếp nhận và quản lý hồ sơ, tài liệu thông minh chống thất lạc, kiểm soát định dạng và mã độc."
    
    # Paths
    STORAGE_DIR: Path = BASE_DIR / "storage"
    TEMP_DIR: Path = BASE_DIR / "storage" / "temp"
    UPLOADS_DIR: Path = BASE_DIR / "storage" / "uploads"
    DATA_DIR: Path = BASE_DIR / "data"
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'data' / 'smart_portal.db'}"

    # Global upload constraints
    MAX_GLOBAL_FILE_SIZE: int = 50 * 1024 * 1024  # 50 MB
    CHUNK_SIZE: int = 64 * 1024  # 64 KB per stream chunk
    
    # Supported Document Types & Configuration Rules
    # document_type -> { allowed_extensions, allowed_mimes, max_size_bytes, label, description }
    DOCUMENT_RULES: Dict[str, dict] = {
        "resume": {
            "label": "CV / Sơ yếu lý lịch",
            "description": "Tài liệu tóm tắt kinh nghiệm và học vấn (PDF, DOCX, DOC)",
            "allowed_extensions": [".pdf", ".docx", ".doc"],
            "allowed_mimes": [
                "application/pdf",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/msword",
                "application/x-zip-compressed",  # docx sometimes reported as zip
                "application/octet-stream"
            ],
            "max_size_bytes": 10 * 1024 * 1024,  # 10 MB
            "max_size_label": "10 MB"
        },
        "portfolio": {
            "label": "Hồ sơ dự án / Portfolio",
            "description": "Tài liệu minh chứng năng lực và sản phẩm (PDF, ZIP, RAR)",
            "allowed_extensions": [".pdf", ".zip", ".rar"],
            "allowed_mimes": [
                "application/pdf",
                "application/zip",
                "application/x-zip-compressed",
                "application/x-rar-compressed",
                "application/vnd.rar",
                "application/octet-stream"
            ],
            "max_size_bytes": 25 * 1024 * 1024,  # 25 MB
            "max_size_label": "25 MB"
        },
        "certificate": {
            "label": "Chứng chỉ / Bằng cấp",
            "description": "Chứng chỉ nghề nghiệp hoặc bằng cấp (PDF, PNG, JPG, JPEG)",
            "allowed_extensions": [".pdf", ".png", ".jpg", ".jpeg"],
            "allowed_mimes": [
                "application/pdf",
                "image/png",
                "image/jpeg",
                "image/pjpeg"
            ],
            "max_size_bytes": 10 * 1024 * 1024,  # 10 MB
            "max_size_label": "10 MB"
        },
        "assignment": {
            "label": "Bài làm / Test kỹ thuật",
            "description": "Bài tập, mã nguồn hoặc kết quả kiểm tra chuyên môn (ZIP, PDF, DOCX)",
            "allowed_extensions": [".zip", ".pdf", ".docx"],
            "allowed_mimes": [
                "application/zip",
                "application/x-zip-compressed",
                "application/pdf",
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/octet-stream"
            ],
            "max_size_bytes": 30 * 1024 * 1024,  # 30 MB
            "max_size_label": "30 MB"
        },
        "identification": {
            "label": "Giấy tờ tùy thân (CCCD / Hộ chiếu)",
            "description": "Ảnh hoặc bản scan CCCD/Hộ chiếu (JPG, PNG, PDF)",
            "allowed_extensions": [".jpg", ".jpeg", ".png", ".pdf"],
            "allowed_mimes": [
                "image/jpeg",
                "image/png",
                "application/pdf"
            ],
            "max_size_bytes": 5 * 1024 * 1024,  # 5 MB
            "max_size_label": "5 MB"
        }
    }

    model_config = {"case_sensitive": True}

settings = Settings()
