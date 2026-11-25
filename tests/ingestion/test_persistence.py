from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from backend.app.services.ingestion.persistence import persist_ingestion


@pytest.fixture
def ingestion_result():
    valid_records = pd.DataFrame(
        [
            {
                "review_text": "Excelente producto",
                "rating": 4.5,
                "review_date": pd.Timestamp("2026-01-15"),
                "product": "Producto A",
                "user_id": "user-1",
                "country": "ES",
                "source": "web",
                "raw_data": {"0": "Excelente producto"},
                "source_row": 2,
            }
        ]
    )

    return {
        "valid_records": valid_records,
        "mapping_details": {"mapping": {"review_text": 0}},
        "summary": {
            "total_records": 2,
            "valid_records": 1,
            "invalid_records": 1,
        },
    }


@pytest.fixture
def db():
    return MagicMock()


def test_persist_ingestion_successfully(db, ingestion_result):
    fake_dataset = SimpleNamespace(reviews=[])

    with (
        patch(
            "backend.app.services.ingestion.persistence.Dataset",
            return_value=fake_dataset,
        ),
        patch(
            "backend.app.services.ingestion.persistence.Review"
        ) as review_class,
    ):
        result = persist_ingestion(
            db,
            filename="reviews.csv",
            file_hash="a" * 64,
            ingestion=ingestion_result,
            csv_metadata={"delimiter": ","},
            original_columns=["review"],
            column_profile={"review": {"type": "text"}},
        )

    assert result is fake_dataset
    assert len(fake_dataset.reviews) == 1

    review = fake_dataset.reviews[0]

    assert review_class.call_args.kwargs["rating"] == Decimal("4.5")
    assert review_class.call_args.kwargs["review_date"] == datetime(2026, 1, 15)
    assert review_class.call_args.kwargs["review_text"] == "Excelente producto"

    db.add.assert_called_once_with(fake_dataset)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(fake_dataset)
    db.rollback.assert_not_called()


def test_persist_ingestion_rolls_back_on_error(db, ingestion_result):
    db.commit.side_effect = RuntimeError("Database error")

    fake_dataset = SimpleNamespace(reviews=[])

    with (
        patch(
            "backend.app.services.ingestion.persistence.Dataset",
            return_value=fake_dataset,
        ),
        patch(
            "backend.app.services.ingestion.persistence.Review"
        ),
        pytest.raises(RuntimeError, match="Database error"),
    ):
        persist_ingestion(
            db,
            filename="reviews.csv",
            file_hash="a" * 64,
            ingestion=ingestion_result,
            csv_metadata={},
            original_columns=["review"],
            column_profile={},
        )

    db.rollback.assert_called_once()


def test_persist_ingestion_rejects_invalid_result(db):
    with pytest.raises(ValueError, match="Invalid ingestion result"):
        persist_ingestion(
            db,
            filename="reviews.csv",
            file_hash="a" * 64,
            ingestion=None,
            csv_metadata={},
            original_columns=[],
            column_profile={},
        )

    db.commit.assert_not_called()