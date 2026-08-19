"""
Tests for storage statistics and system reporting endpoints.
"""
from fastapi.testclient import TestClient

def test_get_storage_statistics(client: TestClient):
    response = client.get("/storage/statistics")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    stats = data["data"]
    assert "total_files" in stats
    assert "total_size_bytes" in stats
    assert "total_size_formatted" in stats
    assert "categories" in stats
    assert len(stats["categories"]) >= 5
    assert "disk_info" in stats
    assert "free_bytes" in stats["disk_info"]


def test_get_document_types(client: TestClient):
    response = client.get("/storage/types")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    types = data["types"]
    assert len(types) >= 5
    type_names = [t["document_type"] for t in types]
    assert "resume" in type_names
    assert "portfolio" in type_names
    assert "certificate" in type_names
    assert "assignment" in type_names
    assert "identification" in type_names


def test_clean_temporary_files(client: TestClient):
    response = client.post("/storage/clean-temp?max_age_seconds=60")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "deleted_count" in data["details"]
