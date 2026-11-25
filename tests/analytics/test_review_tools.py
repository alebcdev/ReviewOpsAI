from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from backend.app.services.analytics.review_tools import (
    get_dataset_info,
    get_review_count,
    get_rating_distribution,
    get_rating_statistics,
    get_reviews,
)


@pytest.fixture
def dataset():
    return SimpleNamespace(
        id=uuid4(),
        filename="reviews.csv",
        status="completed",
        row_count=5,
        valid_row_count=4,
        invalid_row_count=1,
        column_mapping={
            "mapping": {
                "review_text": 0,
                "rating": 1,
                "product": 2,
            },
            "available_roles": [
                "review_text",
                "rating",
                "product",
            ],
        },
    )


@pytest.fixture
def db(dataset):
    session = MagicMock()
    session.get.return_value = dataset
    return session


def test_get_dataset_info_returns_metadata_and_capabilities(db, dataset):
    result = get_dataset_info(db, dataset.id)

    assert result["dataset_id"] == str(dataset.id)
    assert result["filename"] == "reviews.csv"
    assert result["row_count"] == 5
    assert result["valid_row_count"] == 4
    assert result["invalid_row_count"] == 1

    assert result["capabilities"]["review_text"] is True
    assert result["capabilities"]["rating_statistics"] is True
    assert result["capabilities"]["product_analysis"] is True
    assert result["capabilities"]["date_analysis"] is False


def test_get_review_count_returns_count(db, dataset):
    db.scalar.return_value = 4

    result = get_review_count(db, dataset.id)

    assert result == {
        "dataset_id": str(dataset.id),
        "review_count": 4,
    }

    db.scalar.assert_called_once()


def test_get_rating_statistics_returns_calculated_values(db, dataset):
    db.execute.return_value.one.return_value = SimpleNamespace(
        rating_count=4,
        average=Decimal("4.25"),
        minimum=Decimal("3.00"),
        maximum=Decimal("5.00"),
    )

    result = get_rating_statistics(db, dataset.id)

    assert result["rating_count"] == 4
    assert result["average_rating"] == 4.25
    assert result["minimum_rating"] == 3.0
    assert result["maximum_rating"] == 5.0


def test_get_rating_statistics_handles_empty_ratings(db, dataset):
    db.execute.return_value.one.return_value = SimpleNamespace(
        rating_count=0,
        average=None,
        minimum=None,
        maximum=None,
    )

    result = get_rating_statistics(db, dataset.id)

    assert result["rating_count"] == 0
    assert result["average_rating"] is None
    assert result["minimum_rating"] is None
    assert result["maximum_rating"] is None


def test_get_rating_distribution_returns_grouped_values(db, dataset):
    db.execute.return_value.all.return_value = [
        (Decimal("3.00"), 1),
        (Decimal("4.00"), 2),
        (Decimal("5.00"), 1),
    ]

    result = get_rating_distribution(db, dataset.id)

    assert result["distribution"] == [
        {"rating": 3.0, "review_count": 1},
        {"rating": 4.0, "review_count": 2},
        {"rating": 5.0, "review_count": 1},
    ]


def test_get_reviews_returns_paginated_records(db, dataset):
    db.scalars.return_value.all.return_value = [
        SimpleNamespace(
            review_text="Excelente producto",
            source_row=2,
            rating=Decimal("5.00"),
            review_date=None,
            product="Producto A",
            country=None,
            source=None,
        )
    ]

    result = get_reviews(
        db,
        dataset.id,
        limit=10,
        offset=0,
    )

    assert result["count"] == 1
    assert result["limit"] == 10
    assert result["offset"] == 0

    assert result["reviews"] == [
        {
            "review_text": "Excelente producto",
            "source_row": 2,
            "rating": 5.0,
            "product": "Producto A",
        }
    ]


def test_get_rating_statistics_rejects_dataset_without_rating(db, dataset):
    dataset.column_mapping["available_roles"] = ["review_text"]

    with pytest.raises(ValueError, match="rating"):
        get_rating_statistics(db, dataset.id)

    db.execute.assert_not_called()


def test_get_dataset_info_rejects_invalid_dataset_id(db):
    with pytest.raises(ValueError, match="Invalid dataset ID"):
        get_dataset_info(db, "invalid-id")

    db.get.assert_not_called()


def test_get_dataset_info_rejects_missing_dataset(db):
    db.get.return_value = None

    with pytest.raises(ValueError, match="Dataset not found"):
        get_dataset_info(db, uuid4())


def test_get_reviews_rejects_limit_over_100(db, dataset):
    with pytest.raises(ValueError, match="between 1 and 100"):
        get_reviews(db, dataset.id, limit=101)

    db.scalars.assert_not_called()


def test_get_reviews_rejects_negative_offset(db, dataset):
    with pytest.raises(ValueError, match="negative"):
        get_reviews(db, dataset.id, offset=-1)

    db.scalars.assert_not_called()