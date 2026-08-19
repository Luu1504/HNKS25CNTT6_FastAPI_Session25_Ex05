"""
Core business service orchestrating the upload pipeline, atomic operations, rollback engine, and query services.
"""
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple
from fastapi import UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc

from app.core.config import settings
from app.core.exceptions import (
    FileNotFoundException,
    FileTooLargeException,
    EmptyFileException,
    StorageException,
    UnnamedFileException
)
from app.core.security import sanitize_filename, generate_server_filename
from app.core.validator import validate_uploaded_file_rules
from app.db.models import SubmittedFile
from app.schemas.file_schemas import SubmissionFormValidator
from app.services.storage_service import StorageService

class FileService:
    """Provides atomic file operations, validation pipeline, and metadata management."""

    @classmethod
    async def upload_and_process_file(
        cls,
        form_data: SubmissionFormValidator,
        upload_file: UploadFile,
        db: Session
    ) -> SubmittedFile:
        """
        Executes atomic file upload pipeline:
        1. Sanitize original filename and check extension.
        2. Stream upload into staging/temp storage while checking size limits and computing SHA-256.
        3. Validate magic bytes and binary contents.
        4. Move from staging to categorized permanent storage.
        5. Save metadata to DB inside atomic transaction.
        6. Automatic rollback on any failure (no orphan files or phantom DB records).
        """
        # Step 1: Filename sanity check
        raw_filename = upload_file.filename or ""
        safe_stem, safe_ext = sanitize_filename(raw_filename)
        
        doc_type = form_data.document_type.value
        rules = settings.DOCUMENT_RULES[doc_type]
        max_allowed_bytes = rules["max_size_bytes"]
        max_label = rules["max_size_label"]

        # Step 2: Pre-check extension
        allowed_extensions = rules["allowed_extensions"]
        if safe_ext.lower() not in [ext.lower() for ext in allowed_extensions]:
            from app.core.exceptions import InvalidFileExtensionException
            raise InvalidFileExtensionException(
                extension=safe_ext,
                allowed_extensions=allowed_extensions,
                document_type=doc_type
            )

        # Step 3: Stream to Temporary File with live size & hash computation
        temp_id, temp_file_path = StorageService.create_temp_file_path()
        sha256_hasher = hashlib.sha256()
        total_bytes_written = 0

        try:
            with open(temp_file_path, "wb") as f_out:
                while True:
                    chunk = await upload_file.read(settings.CHUNK_SIZE)
                    if not chunk:
                        break
                    
                    total_bytes_written += len(chunk)
                    if total_bytes_written > max_allowed_bytes:
                        raise FileTooLargeException(
                            size_bytes=total_bytes_written,
                            max_bytes=max_allowed_bytes,
                            max_label=max_label
                        )
                    
                    sha256_hasher.update(chunk)
                    f_out.write(chunk)

            # Step 4: Check if file is empty
            if total_bytes_written == 0:
                raise EmptyFileException("File tải lên không có dữ liệu (kích thước 0 bytes).")

            # Step 5: Validate Magic Bytes & Real MIME
            verified_mime = validate_uploaded_file_rules(
                file_path=temp_file_path,
                document_type=doc_type,
                safe_ext=safe_ext,
                client_content_type=upload_file.content_type
            )

            # Step 6: Generate unique server filename
            server_filename = generate_server_filename(safe_stem, safe_ext)

            # Step 7: Move to permanent storage
            permanent_abs_path, relative_storage_path = StorageService.move_to_permanent_storage(
                temp_path=temp_file_path,
                document_type=doc_type,
                server_filename=server_filename
            )

        except Exception as e:
            # ROLLBACK STAGE 1: Clean up temp file
            StorageService.remove_file_safely(temp_file_path)
            raise e

        # Step 8: Save metadata to Database within transaction
        db_record = None
        try:
            checksum = sha256_hasher.hexdigest()
            size_formatted = StorageService.format_size(total_bytes_written)

            # Restore original display filename nicely (with extension)
            original_display_name = f"{safe_stem}{safe_ext}"

            db_record = SubmittedFile(
                applicant_id=form_data.applicant_id,
                full_name=form_data.full_name,
                email=form_data.email,
                phone_number=form_data.phone_number,
                job_position=form_data.job_position,
                document_type=doc_type,
                notes=form_data.notes,
                original_filename=original_display_name,
                server_filename=server_filename,
                storage_path=relative_storage_path,
                file_size_bytes=total_bytes_written,
                file_size_formatted=size_formatted,
                content_type=verified_mime,
                file_extension=safe_ext,
                checksum_sha256=checksum,
                is_deleted=False
            )
            
            db.add(db_record)
            db.commit()
            db.refresh(db_record)
            return db_record

        except Exception as db_err:
            # ROLLBACK STAGE 2: Delete moved permanent file and rollback DB
            db.rollback()
            StorageService.remove_file_safely(permanent_abs_path)
            raise StorageException(f"Lỗi khi lưu thông tin metadata vào cơ sở dữ liệu: {str(db_err)}")

    @classmethod
    def get_file_by_id(cls, file_id: str, db: Session) -> SubmittedFile:
        """Finds active file metadata by ID."""
        record = db.query(SubmittedFile).filter(
            SubmittedFile.id == file_id,
            SubmittedFile.is_deleted == False
        ).first()
        
        if not record:
            raise FileNotFoundException(file_id=file_id)
        return record

    @classmethod
    def get_file_for_download(cls, file_id: str, db: Session) -> Tuple[Path, str, str]:
        """
        Prepares file for secure download/preview.
        Returns: (absolute_file_path, original_filename, content_type)
        """
        record = cls.get_file_by_id(file_id, db)
        abs_path = StorageService.resolve_file_path(record.storage_path)

        if not abs_path.exists() or not abs_path.is_file():
            raise FileNotFoundException(file_id=file_id)

        return abs_path, record.original_filename, record.content_type

    @classmethod
    def delete_file(cls, file_id: str, db: Session, hard_delete: bool = True) -> bool:
        """Deletes file physically from storage and updates/removes DB record."""
        record = cls.get_file_by_id(file_id, db)
        
        # 1. Delete physical file
        try:
            abs_path = StorageService.resolve_file_path(record.storage_path)
            StorageService.remove_file_safely(abs_path)
        except Exception:
            pass

        # 2. Update/Delete DB record
        if hard_delete:
            db.delete(record)
        else:
            record.is_deleted = True
            
        db.commit()
        return True

    @classmethod
    def list_files(
        cls,
        db: Session,
        page: int = 1,
        page_size: int = 20,
        document_type: Optional[str] = None,
        applicant_id: Optional[str] = None,
        search: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Tuple[int, List[SubmittedFile]]:
        """Queries and filters files with pagination."""
        query = db.query(SubmittedFile).filter(SubmittedFile.is_deleted == False)

        if document_type:
            query = query.filter(SubmittedFile.document_type == document_type)
        if applicant_id:
            query = query.filter(SubmittedFile.applicant_id == applicant_id.strip().upper())
        if search:
            search_pattern = f"%{search.strip()}%"
            query = query.filter(
                or_(
                    SubmittedFile.full_name.ilike(search_pattern),
                    SubmittedFile.email.ilike(search_pattern),
                    SubmittedFile.applicant_id.ilike(search_pattern),
                    SubmittedFile.job_position.ilike(search_pattern),
                    SubmittedFile.original_filename.ilike(search_pattern),
                )
            )
        if date_from:
            query = query.filter(SubmittedFile.created_at >= date_from)
        if date_to:
            query = query.filter(SubmittedFile.created_at <= date_to)

        total = query.count()
        offset = (page - 1) * page_size
        items = query.order_by(desc(SubmittedFile.created_at)).offset(offset).limit(page_size).all()
        return total, items
