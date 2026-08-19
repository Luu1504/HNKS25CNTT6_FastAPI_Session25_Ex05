"""
Tests for form and file validation errors (Missing fields, whitespace, email, bad types, empty file, MIME spoofing).
"""
import io
from pathlib import Path
from fastapi.testclient import TestClient

def test_missing_required_form_fields(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_cv.pdf"
    with open(file_path, "rb") as f:
        # Missing full_name and email
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "VALIDATION_ERROR"


def test_whitespace_only_form_fields(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_cv.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "     ",  # Whitespace only
                "email": "test@gmail.com",
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "VALIDATION_ERROR"


def test_invalid_email_format(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_cv.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "Nguyen Van A",
                "email": "invalid-email-address",  # No @ or domain
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )

    assert response.status_code == 422
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "VALIDATION_ERROR"


def test_invalid_document_type(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_cv.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "Nguyen Van A",
                "email": "nguyen@gmail.com",
                "job_position": "Backend Developer",
                "document_type": "unknown_invalid_type"  # Invalid
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )

    assert response.status_code in [400, 422]
    data = response.json()
    assert data["success"] is False


def test_empty_file_rejected(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "empty_file.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "Nguyen Van A",
                "email": "nguyen@gmail.com",
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("empty_file.pdf", f, "application/pdf")}
        )

    assert response.status_code == 400
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "EMPTY_FILE"


def test_invalid_file_extension_for_document_type(client: TestClient, sample_files_dir: Path):
    # Resume expects .pdf, .docx, .doc. Uploading .png should be rejected.
    file_path = sample_files_dir / "sample_certificate.png"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "Nguyen Van A",
                "email": "nguyen@gmail.com",
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("sample_certificate.png", f, "image/png")}
        )

    assert response.status_code == 400
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "INVALID_FILE_EXTENSION"


def test_magic_bytes_spoofing_rejected(client: TestClient, sample_files_dir: Path):
    # fake_resume_as_pdf.pdf has .pdf extension but contains MZ executable header
    file_path = sample_files_dir / "fake_resume_as_pdf.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-001",
                "full_name": "Nguyen Van A",
                "email": "nguyen@gmail.com",
                "job_position": "Backend Developer",
                "document_type": "resume"
            },
            files={"file": ("fake_resume_as_pdf.pdf", f, "application/pdf")}
        )

    assert response.status_code in [400, 415]
    data = response.json()
    assert data["success"] is False
    assert data["error_code"] == "MIME_TYPE_MISMATCH"
