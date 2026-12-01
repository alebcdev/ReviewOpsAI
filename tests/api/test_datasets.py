from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from backend.app.db.session import get_db
from backend.app.main import app


client = TestClient(app)


@pytest.fixture
def fake_db():
    class FakeDB:
        rows = []
        error = None
        statement = None

        def scalars(self, statement):
            self.statement = statement
            if self.error is not None:
                raise self.error
            return SimpleNamespace(all=lambda: self.rows)

        def execute(self, statement):
            self.statement = statement
            if self.error is not None:
                raise self.error
            if "FROM reviews" in str(statement):
                return SimpleNamespace(all=lambda: [])
            return SimpleNamespace(all=lambda: self.rows)

        def get(self, model, dataset_id):
            if self.error is not None:
                raise self.error
            return next(
                (
                    dataset
                    for dataset in self.rows
                    if dataset.id == dataset_id
                ),
                None,
            )

    db = FakeDB()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    yield db
    app.dependency_overrides.clear()


def _dataset(
    dataset_id: str,
    filename: str,
    created_at: datetime,
    *,
    row_count: int,
    valid_row_count: int,
    invalid_row_count: int,
    status: str = "completed",
    file_hash: str | None = None,
    column_mapping: dict | None = None,
):
    return SimpleNamespace(
        id=UUID(dataset_id),
        filename=filename,
        file_hash=file_hash or dataset_id.replace("-", "").ljust(64, "0"),
        column_mapping=column_mapping or {},
        created_at=created_at,
        row_count=row_count,
        valid_row_count=valid_row_count,
        invalid_row_count=invalid_row_count,
        status=status,
    )


def test_list_datasets_returns_persisted_counts_in_requested_order(fake_db):
    latest_id = "00000000-0000-0000-0000-000000000003"
    tie_break_id = "00000000-0000-0000-0000-000000000002"
    older_id = "00000000-0000-0000-0000-000000000001"
    latest_time = datetime(2026, 11, 26, 12, 15, tzinfo=timezone.utc)
    older_time = datetime(2026, 11, 25, 12, 15, tzinfo=timezone.utc)
    fake_db.rows = [
        _dataset(
            latest_id,
            "latest.csv",
            latest_time,
            row_count=123,
            valid_row_count=119,
            invalid_row_count=4,
        ),
        _dataset(
            tie_break_id,
            "tie-break.csv",
            latest_time,
            row_count=10,
            valid_row_count=8,
            invalid_row_count=2,
        ),
        _dataset(
            older_id,
            "older.csv",
            older_time,
            row_count=5,
            valid_row_count=5,
            invalid_row_count=0,
            status="processing",
        ),
    ]

    response = client.get("/api/v1/datasets")

    assert response.status_code == 200
    payload = response.json()
    assert [item["dataset_id"] for item in payload["datasets"]] == [
        latest_id,
        tie_break_id,
        older_id,
    ]
    assert payload["datasets"][0] == {
        "dataset_id": latest_id,
        "filename": "latest.csv",
        "created_at": "2026-11-26T12:15:00Z",
        "row_count": 123,
        "valid_row_count": 119,
        "invalid_row_count": 4,
        "status": "completed",
        "content_group": None,
    }
    assert payload["datasets"][2]["status"] == "processing"

    statement = str(fake_db.statement)
    assert (
        "ORDER BY datasets.created_at DESC, datasets.id DESC"
        in statement
    )
    assert "reviews" not in statement


def test_list_datasets_returns_empty_list_when_database_has_no_rows(fake_db):
    response = client.get("/api/v1/datasets")

    assert response.status_code == 200
    assert response.json() == {"datasets": []}


def test_list_datasets_returns_http_500_on_database_error(fake_db):
    fake_db.error = SQLAlchemyError("database unavailable")

    response = client.get("/api/v1/datasets")

    assert response.status_code == 500
    assert response.json()["detail"] == "Could not retrieve datasets."


def test_list_datasets_includes_duplicate_group_without_exposing_hash(fake_db):
    timestamp = datetime(2026, 11, 26, 12, 15, tzinfo=timezone.utc)
    content_hash = "a" * 64
    fake_db.rows = [
        _dataset(
            "00000000-0000-0000-0000-000000000002",
            "second.csv",
            timestamp,
            row_count=5,
            valid_row_count=5,
            invalid_row_count=0,
            file_hash=content_hash,
            column_mapping={"mapping": {"review_text": 0}},
        ),
        _dataset(
            "00000000-0000-0000-0000-000000000001",
            "first.csv",
            timestamp,
            row_count=5,
            valid_row_count=5,
            invalid_row_count=0,
            file_hash=content_hash,
            column_mapping={"mapping": {"review_text": 0}},
        ),
    ]

    response = client.get("/api/v1/datasets")

    assert response.status_code == 200
    payload = response.json()
    assert payload["datasets"][0]["content_group"] == {
        "canonical_dataset_id": "00000000-0000-0000-0000-000000000001",
        "import_count": 2,
        "match_type": "sha256",
        "mapping_variants": False,
    }
    assert "file_hash" not in payload["datasets"][0]


def test_overview_endpoint_returns_empty_metrics(fake_db):
    response = client.get("/api/v1/datasets/overview")

    assert response.status_code == 200
    assert response.json() == {
        "imports": {
            "import_count": 0,
            "unique_content_count": 0,
            "duplicate_import_count": 0,
            "mapping_variant_group_count": 0,
        },
        "records": {
            "total": 0,
            "valid": 0,
            "invalid": 0,
            "valid_percent": 0.0,
        },
        "ratings": {
            "available": False,
            "rated_review_count": 0,
            "average_rating": None,
            "distribution": [],
        },
        "imports_over_time": [],
        "recent_imports": [],
    }


def test_overview_endpoint_returns_http_500_on_database_error(fake_db):
    fake_db.error = SQLAlchemyError("database unavailable")

    response = client.get("/api/v1/datasets/overview")

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Could not retrieve the dataset overview."
    )


def test_dataset_summary_returns_metrics_and_optional_fields(fake_db):
    dataset_id = "00000000-0000-0000-0000-000000000001"
    fake_db.rows = [
        _dataset(
            dataset_id,
            "reviews.csv",
            datetime(2026, 11, 26, 12, 15, tzinfo=timezone.utc),
            row_count=5,
            valid_row_count=4,
            invalid_row_count=1,
            column_mapping={
                "mapping": {"review_text": 0},
                "available_roles": ["review_text", "country"],
            },
        )
    ]

    response = client.get(f"/api/v1/datasets/{dataset_id}/summary")

    assert response.status_code == 200
    payload = response.json()
    assert payload["records"] == {
        "total": 5,
        "valid": 4,
        "invalid": 1,
        "valid_percent": 80.0,
    }
    assert payload["ratings"] == {
        "available": False,
        "rated_review_count": 0,
        "average_rating": None,
        "distribution": [],
    }
    assert payload["available_fields"] == {
        "rating": False,
        "product": False,
        "review_date": False,
        "user_id": False,
        "country": True,
        "source": False,
    }
    assert payload["content_group"] is None


def test_dataset_summary_invalid_uuid_returns_422(fake_db):
    response = client.get("/api/v1/datasets/not-a-uuid/summary")

    assert response.status_code == 422


def test_dataset_summary_missing_dataset_returns_404(fake_db):
    response = client.get(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000001/summary"
    )

    assert response.status_code == 404


def test_dataset_summary_non_completed_dataset_returns_409(fake_db):
    dataset_id = "00000000-0000-0000-0000-000000000001"
    fake_db.rows = [
        _dataset(
            dataset_id,
            "processing.csv",
            datetime(2026, 11, 26, 12, 15, tzinfo=timezone.utc),
            row_count=5,
            valid_row_count=0,
            invalid_row_count=0,
            status="processing",
        )
    ]

    response = client.get(f"/api/v1/datasets/{dataset_id}/summary")

    assert response.status_code == 409


def test_dataset_summary_returns_http_500_on_database_error(fake_db):
    fake_db.error = SQLAlchemyError("database unavailable")

    response = client.get(
        "/api/v1/datasets/00000000-0000-0000-0000-000000000001/summary"
    )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Could not retrieve the dataset summary."
    )
