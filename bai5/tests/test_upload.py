"""
Tests for successful file upload flows and normalization.
"""
from pathlib import Path
from fastapi.testclient import TestClient

def test_upload_valid_resume_pdf(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_cv.pdf"
    assert file_path.exists(), "Sample CV file must exist"

    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "uv-2026-001",
                "full_name": "  nguyen   van   a  ",
                "email": "  UngVien.A@Company.COM  ",
                "phone_number": "0987-654-321",
                "job_position": "Senior Backend FastAPI Developer",
                "document_type": "resume",
                "notes": "Ứng viên có 3 năm kinh nghiệm với Python và FastAPI."
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )

    assert response.status_code == 201, response.text
    data = response.json()
    assert data["success"] is True
    file_info = data["data"]
    
    # Assert normalization
    assert file_info["applicant_id"] == "UV-2026-001"
    assert file_info["full_name"] == "Nguyen Van A"
    assert file_info["email"] == "ungvien.a@company.com"
    assert file_info["phone_number"] == "0987654321"
    assert file_info["document_type"] == "resume"
    assert file_info["content_type"] == "application/pdf"
    assert file_info["file_extension"] == ".pdf"
    assert len(file_info["checksum_sha256"]) == 64
    assert "id" in file_info


def test_upload_valid_portfolio_zip(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_portfolio.zip"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-002",
                "full_name": "Tran Thi B",
                "email": "tranthib@gmail.com",
                "job_position": "Fullstack Engineer",
                "document_type": "portfolio",
                "notes": "Hồ sơ dự án mã nguồn mở."
            },
            files={"file": ("sample_portfolio.zip", f, "application/zip")}
        )

    assert response.status_code == 201
    data = response.json()
    assert data["data"]["document_type"] == "portfolio"
    assert data["data"]["content_type"] in ["application/zip", "application/x-zip-compressed"]


def test_upload_valid_certificate_png(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "sample_certificate.png"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-003",
                "full_name": "Le Van C",
                "email": "levanc@gmail.com",
                "job_position": "DevOps Engineer",
                "document_type": "certificate"
            },
            files={"file": ("sample_certificate.png", f, "image/png")}
        )

    assert response.status_code == 201
    data = response.json()
    assert data["data"]["content_type"] == "image/png"


def test_upload_multidot_filename(client: TestClient, sample_files_dir: Path):
    file_path = sample_files_dir / "my.profile.final.v2.pdf"
    with open(file_path, "rb") as f:
        response = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-004",
                "full_name": "Pham Van D",
                "email": "phamvand@gmail.com",
                "job_position": "Data Engineer",
                "document_type": "resume"
            },
            files={"file": ("my.profile.final.v2.pdf", f, "application/pdf")}
        )

    assert response.status_code == 201
    data = response.json()
    assert data["data"]["file_extension"] == ".pdf"
    assert "my_profile_final_v2" in data["data"]["server_filename"]
