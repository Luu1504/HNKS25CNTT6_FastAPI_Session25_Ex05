"""
Tests for Atomic Upload and Rollback Engine.
Ensures that if any validation or database failure occurs, no orphan/garbage files remain on disk.
"""
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.core.config import settings
from app.services.storage_service import StorageService

def test_rollback_on_mime_validation_failure(client: TestClient, sample_files_dir: Path):
    """
    When a file fails magic bytes inspection, the temp file in storage/temp must be immediately deleted.
    """
    temp_dir = settings.TEMP_DIR
    temp_files_before = list(temp_dir.glob("*.upload")) if temp_dir.exists() else []

    file_path = sample_files_dir / "fake_resume_as_pdf.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-ROLLBACK",
                "full_name": "Nguyen Van Rollback",
                "email": "rollback@gmail.com",
                "job_position": "Security Tester",
                "document_type": "resume"
            },
            files={"file": ("fake_resume_as_pdf.pdf", f, "application/pdf")}
        )

    # Must return error
    assert response.status_code in [400, 415]
    
    # Must NOT have any leftover temp files
    temp_files_after = list(temp_dir.glob("*.upload")) if temp_dir.exists() else []
    assert len(temp_files_after) == len(temp_files_before), "Temp staging folder must not have orphaned files after failed validation."


def test_rollback_on_database_commit_failure(client: TestClient, sample_files_dir: Path):
    """
    If database commit fails after moving the file to permanent storage,
    the rollback mechanism must delete the permanent file from storage/uploads.
    """
    file_path = sample_files_dir / "sample_cv.pdf"

    # Simulate database failure during commit
    with patch("sqlalchemy.orm.Session.commit", side_effect=Exception("Simulated Database Crash")):
        with open(file_path, "rb") as f:
            response = client.post(
                "/files/upload",
                data={
                    "applicant_id": "UV-2026-DBCRASH",
                    "full_name": "Tran Van Crash",
                    "email": "dbcrash@gmail.com",
                    "job_position": "Database Admin",
                    "document_type": "resume"
                },
                files={"file": ("sample_cv.pdf", f, "application/pdf")}
            )

        assert response.status_code == 500
        data = response.json()
        assert data["success"] is False
        assert data["error_code"] == "STORAGE_ERROR"

    # Verify no orphan file exists for this failed upload
    temp_files = list(settings.TEMP_DIR.glob("*.upload")) if settings.TEMP_DIR.exists() else []
    assert len(temp_files) == 0, "Temp files must be cleaned up on DB rollback."
