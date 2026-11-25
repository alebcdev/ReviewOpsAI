from fastapi.testclient import TestClient

from backend.app.api.routes import ingestion as ingestion_module
from backend.app.core.config import settings
from backend.app.main import app


def fake_prepared_ingestion(file_path):
    return {
        "metadata": {
            "filename": file_path.name,
            "encoding": "utf-8",
            "delimiter": ",",
            "has_header": True,
            "original_columns": ["comentario"],
            "column_count": 1,
            "row_count": 1,
            "warnings": [],
        },
        "profiles": [],
        "detections": [],
        "mapping_details": {
            "mapping": {
                "review_text": 0,
            }
        },
        "preview": {
            "columns": [
                {"position": 0, "name": "comentario"}
            ],
            "rows": [
                ["Excelente producto"]
            ],
        },
    }


def test_upload_csv_successfully(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)
    monkeypatch.setattr(
        ingestion_module,
        "prepare_ingestion",
        fake_prepared_ingestion,
    )

    client = TestClient(app)

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "reviews.csv",
                b"comentario\nExcelente producto\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["filename"] == "reviews.csv"
    assert data["metadata"]["filename"] == "reviews.csv"
    assert data["metadata"]["row_count"] == 1
    assert "ingestion_id" in data
    assert data["preview"]["rows"][0][0] == "Excelente producto"

    stored_files = list(tmp_path.glob("*.csv"))

    assert len(stored_files) == 1
    assert stored_files[0].read_bytes() == (
        b"comentario\nExcelente producto\n"
    )


def test_upload_rejects_non_csv_file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)

    client = TestClient(app)

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "reviews.txt",
                b"Some text",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415
    assert list(tmp_path.iterdir()) == []


def test_upload_rejects_empty_file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)

    client = TestClient(app)

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "empty.csv",
                b"",
                "text/csv",
            )
        },
    )

    assert response.status_code == 400
    assert list(tmp_path.iterdir()) == []


def test_upload_rejects_files_over_size_limit(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)
    monkeypatch.setattr(
        ingestion_module,
        "MAX_UPLOAD_SIZE",
        4,
    )

    client = TestClient(app)

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "large.csv",
                b"123456789",
                "text/csv",
            )
        },
    )

    assert response.status_code == 413
    assert list(tmp_path.iterdir()) == []


def test_upload_returns_422_when_pipeline_rejects_file(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)

    def raise_value_error(file_path):
        raise ValueError("Invalid CSV structure.")

    monkeypatch.setattr(
        ingestion_module,
        "prepare_ingestion",
        raise_value_error,
    )

    client = TestClient(app)

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "invalid.csv",
                b"invalid,csv\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid CSV structure."
    assert list(tmp_path.iterdir()) == []


def test_upload_cleans_file_when_unexpected_error_occurs(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(settings, "uploads_dir", tmp_path)

    def raise_unexpected_error(file_path):
        raise RuntimeError("Unexpected processing error.")

    monkeypatch.setattr(
        ingestion_module,
        "prepare_ingestion",
        raise_unexpected_error,
    )

    client = TestClient(
        app,
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/v1/ingestions",
        files={
            "file": (
                "reviews.csv",
                b"comentario\nExcelente\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 500
    assert list(tmp_path.iterdir()) == []