"""
Tests for file queries, downloads, previews, and deletion operations.
"""
from pathlib import Path
from fastapi.testclient import TestClient

def test_file_lifecycle_flow(client: TestClient, sample_files_dir: Path):
    """
    Tests complete lifecycle: Upload -> List -> Get Info -> Download -> Preview -> Delete -> Verify 404.
    """
    file_path = sample_files_dir / "sample_cv.pdf"
    
    # 1. Upload
    with open(file_path, "rb") as f:
        up_res = client.post(
            "/files/upload",
            data={
                "applicant_id": "UV-2026-LIFE",
                "full_name": "Doan Van Lifecycle",
                "email": "lifecycle@gmail.com",
                "job_position": "QA Lead",
                "document_type": "resume",
                "notes": "Testing file lifecycle"
            },
            files={"file": ("sample_cv.pdf", f, "application/pdf")}
        )
    assert up_res.status_code == 201
    file_data = up_res.json()["data"]
    file_id = file_data["id"]

    # 2. List files
    list_res = client.get(f"/files?document_type=resume&search=Lifecycle")
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert list_data["success"] is True
    assert list_data["total"] >= 1
    assert any(item["id"] == file_id for item in list_data["items"])

    # 3. Get file info
    info_res = client.get(f"/files/{file_id}")
    assert info_res.status_code == 200
    info_data = info_res.json()["data"]
    assert info_data["id"] == file_id
    assert info_data["applicant_id"] == "UV-2026-LIFE"

    # 4. Download file
    dl_res = client.get(f"/files/{file_id}/download")
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert "attachment" in dl_res.headers.get("content-disposition", "")
    assert len(dl_res.content) > 0

    # 5. Preview file
    prev_res = client.get(f"/files/{file_id}/preview")
    assert prev_res.status_code == 200
    assert "inline" in prev_res.headers.get("content-disposition", "")

    # 6. Delete file
    del_res = client.delete(f"/files/{file_id}")
    assert del_res.status_code == 200
    assert del_res.json()["success"] is True

    # 7. Verify file is no longer accessible
    get_after_del = client.get(f"/files/{file_id}")
    assert get_after_del.status_code == 404
    assert get_after_del.json()["error_code"] == "FILE_NOT_FOUND"


def test_get_non_existent_file(client: TestClient):
    response = client.get("/files/non-existent-uuid-12345")
    assert response.status_code == 404
    assert response.json()["error_code"] == "FILE_NOT_FOUND"


def test_download_non_existent_file(client: TestClient):
    response = client.get("/files/non-existent-uuid-12345/download")
    assert response.status_code == 404
    assert response.json()["error_code"] == "FILE_NOT_FOUND"
