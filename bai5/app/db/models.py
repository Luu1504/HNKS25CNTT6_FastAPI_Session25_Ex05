"""
SQLAlchemy ORM models for file submissions.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, BigInteger, Text, Boolean, DateTime
from app.db.database import Base

def get_utc_now():
    return datetime.now(timezone.utc)

class SubmittedFile(Base):
    """Stores metadata of uploaded and verified files."""
    __tablename__ = "submitted_files"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    
    # Form metadata
    applicant_id = Column(String(50), nullable=False, index=True)
    full_name = Column(String(100), nullable=False, index=True)
    email = Column(String(150), nullable=False, index=True)
    phone_number = Column(String(20), nullable=True)
    job_position = Column(String(150), nullable=False)
    document_type = Column(String(50), nullable=False, index=True)
    notes = Column(Text, nullable=True)
    
    # File storage metadata
    original_filename = Column(String(255), nullable=False)
    server_filename = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)  # Relative path to storage dir
    file_size_bytes = Column(BigInteger, nullable=False)
    file_size_formatted = Column(String(50), nullable=False)
    content_type = Column(String(100), nullable=False)
    file_extension = Column(String(20), nullable=False)
    checksum_sha256 = Column(String(64), nullable=False, index=True)
    
    # Status & Audit
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now, nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "applicant_id": self.applicant_id,
            "full_name": self.full_name,
            "email": self.email,
            "phone_number": self.phone_number,
            "job_position": self.job_position,
            "document_type": self.document_type,
            "notes": self.notes,
            "original_filename": self.original_filename,
            "server_filename": self.server_filename,
            "file_size_bytes": self.file_size_bytes,
            "file_size_formatted": self.file_size_formatted,
            "content_type": self.content_type,
            "file_extension": self.file_extension,
            "checksum_sha256": self.checksum_sha256,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
