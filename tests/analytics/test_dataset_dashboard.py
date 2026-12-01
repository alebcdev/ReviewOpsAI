from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID

from backend.app.services.analytics.dataset_dashboard import (
    RECENT_IMPORT_LIMIT,
    _completed_content_groups,
    get_global_dataset_overview,
)


def _dataset(
    identifier: int,
    content_hash: str,
    created_at: datetime,
    *,
    row_count: int,
    valid_row_count: int,
    invalid_row_count: int,
    mapping: dict | None = None,
    status: str = "completed",
):
    return SimpleNamespace(
        id=UUID(int=identifier),
        file_hash=content_hash,
        created_at=created_at,
        filename=f"dataset-{identifier}.csv",
        status=status,
        row_count=row_count,
        valid_row_count=valid_row_count,
        invalid_row_count=invalid_row_count,
        column_mapping=mapping or {},
    )


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return self.rows


class FakeAnalyticsDB:
    def __init__(self, datasets, ratings):
        self.datasets = datasets
        self.ratings = ratings
        self.rating_dataset_ids = None
        self.statements = []

    def execute(self, statement):
        self.statements.append(statement)
        if "FROM reviews" not in str(statement):
            return FakeResult(self.datasets)

        params = statement.compile().params.values()
        self.rating_dataset_ids = next(
            value
            for value in params
            if isinstance(value, (tuple, list))
            and all(isinstance(item, UUID) for item in value)
        )
        grouped_ratings = {}
        for dataset_id, rating in self.ratings:
            if dataset_id not in self.rating_dataset_ids or rating is None:
                continue
            grouped_ratings[rating] = grouped_ratings.get(rating, 0) + 1

        return FakeResult(
            [
                (rating, count)
                for rating, count in sorted(grouped_ratings.items())
            ]
        )


def test_empty_database_returns_zero_metrics_and_no_rating_query():
    db = FakeAnalyticsDB([], [])

    result = get_global_dataset_overview(db)

    assert result == {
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
    assert len(db.statements) == 1


def test_single_dataset_uses_persisted_counts_and_null_ratings():
    dataset = _dataset(
        1,
        "a" * 64,
        datetime(2026, 12, 1, 12, tzinfo=timezone.utc),
        row_count=4,
        valid_row_count=3,
        invalid_row_count=1,
        mapping={"available_roles": ["review_text", "rating"]},
    )
    db = FakeAnalyticsDB([dataset], [(dataset.id, None)])

    result = get_global_dataset_overview(db)

    assert result["imports"] == {
        "import_count": 1,
        "unique_content_count": 1,
        "duplicate_import_count": 0,
        "mapping_variant_group_count": 0,
    }
    assert result["records"] == {
        "total": 4,
        "valid": 3,
        "invalid": 1,
        "valid_percent": 75.0,
    }
    assert result["ratings"] == {
        "available": False,
        "rated_review_count": 0,
        "average_rating": None,
        "distribution": [],
    }
    assert result["imports_over_time"] == [
        {
            "period": "2026-12-01",
            "import_count": 1,
            "unique_content_count": 1,
        }
    ]


def test_duplicate_imports_use_oldest_representative_and_weight_ratings():
    first_day = datetime(2026, 11, 30, 23, tzinfo=timezone.utc)
    next_day = datetime(2026, 12, 1, 1, tzinfo=timezone.utc)
    mapping_a = {
        "available_roles": ["review_text", "rating"],
        "mapping": {"review_text": 0, "rating": 1},
    }
    mapping_a_reordered = {
        "mapping": {"rating": 1, "review_text": 0},
        "available_roles": ["review_text", "rating"],
    }
    datasets = [
        _dataset(
            1,
            "a" * 64,
            first_day,
            row_count=2,
            valid_row_count=2,
            invalid_row_count=0,
            mapping=mapping_a,
        ),
        _dataset(
            2,
            "a" * 64,
            next_day,
            row_count=100,
            valid_row_count=100,
            invalid_row_count=0,
            mapping=mapping_a_reordered,
        ),
        _dataset(
            3,
            "b" * 64,
            next_day,
            row_count=3,
            valid_row_count=2,
            invalid_row_count=1,
            mapping=mapping_a,
        ),
    ]
    ratings = [
        (datasets[0].id, Decimal("5.00")),
        (datasets[0].id, Decimal("4.50")),
        (datasets[2].id, Decimal("3.00")),
        (datasets[1].id, Decimal("1.00")),
    ]
    db = FakeAnalyticsDB(datasets, ratings)

    result = get_global_dataset_overview(db)

    assert db.rating_dataset_ids == [datasets[0].id, datasets[2].id]
    assert result["imports"] == {
        "import_count": 3,
        "unique_content_count": 2,
        "duplicate_import_count": 1,
        "mapping_variant_group_count": 0,
    }
    assert result["records"] == {
        "total": 5,
        "valid": 4,
        "invalid": 1,
        "valid_percent": 80.0,
    }
    assert result["ratings"]["rated_review_count"] == 3
    assert result["ratings"]["average_rating"] == float(
        Decimal("12.5") / 3
    )
    assert result["ratings"]["distribution"] == [
        {"rating": 3.0, "review_count": 1},
        {"rating": 4.5, "review_count": 1},
        {"rating": 5.0, "review_count": 1},
    ]
    assert result["imports_over_time"] == [
        {
            "period": "2026-11-30",
            "import_count": 1,
            "unique_content_count": 1,
        },
        {
            "period": "2026-12-01",
            "import_count": 2,
            "unique_content_count": 1,
        },
    ]


def test_mapping_comparison_ignores_object_key_order_but_not_values():
    timestamp = datetime(2026, 12, 1, tzinfo=timezone.utc)
    first = _dataset(
        10,
        "c" * 64,
        timestamp,
        row_count=1,
        valid_row_count=1,
        invalid_row_count=0,
        mapping={"mapping": {"review_text": 0, "rating": 1}},
    )
    same_mapping = _dataset(
        11,
        "c" * 64,
        timestamp,
        row_count=1,
        valid_row_count=1,
        invalid_row_count=0,
        mapping={"mapping": {"rating": 1, "review_text": 0}},
    )
    different_mapping = _dataset(
        12,
        "c" * 64,
        timestamp,
        row_count=1,
        valid_row_count=1,
        invalid_row_count=0,
        mapping={"mapping": {"rating": 2, "review_text": 0}},
    )

    _, same_group = _completed_content_groups([first, same_mapping])
    _, variant_group = _completed_content_groups(
        [first, same_mapping, different_mapping]
    )

    assert same_group["c" * 64]["mapping_variants"] is False
    assert variant_group["c" * 64]["mapping_variants"] is True
    assert variant_group["c" * 64]["canonical_dataset_id"] == str(first.id)


def test_mapping_comparison_ignores_detection_metadata():
    timestamp = datetime(2026, 12, 1, tzinfo=timezone.utc)
    first = _dataset(
        13,
        "e" * 64,
        timestamp,
        row_count=1,
        valid_row_count=1,
        invalid_row_count=0,
        mapping={
            "mapping": {"review_text": 0},
            "columns": [{"confidence": 0.9}],
        },
    )
    second = _dataset(
        14,
        "e" * 64,
        timestamp,
        row_count=1,
        valid_row_count=1,
        invalid_row_count=0,
        mapping={
            "mapping": {"review_text": 0},
            "columns": [{"confidence": 0.95}],
        },
    )

    _, groups = _completed_content_groups([first, second])

    assert groups["e" * 64]["mapping_variants"] is False


def test_equal_timestamp_uses_ascending_uuid_as_representative():
    timestamp = datetime(2026, 12, 1, tzinfo=timezone.utc)
    larger_id = _dataset(
        20,
        "d" * 64,
        timestamp,
        row_count=99,
        valid_row_count=99,
        invalid_row_count=0,
    )
    smaller_id = _dataset(
        19,
        "d" * 64,
        timestamp,
        row_count=2,
        valid_row_count=2,
        invalid_row_count=0,
    )

    representatives, groups = _completed_content_groups(
        [larger_id, smaller_id]
    )

    assert representatives["d" * 64] is smaller_id
    assert groups["d" * 64]["canonical_dataset_id"] == str(smaller_id.id)


def test_dataset_summary_uses_roles_and_reports_content_group(monkeypatch):
    timestamp = datetime(2026, 12, 1, tzinfo=timezone.utc)
    representative = _dataset(
        30,
        "f" * 64,
        timestamp,
        row_count=4,
        valid_row_count=3,
        invalid_row_count=1,
        mapping={
            "mapping": {"review_text": 0, "rating": 1},
            "available_roles": ["review_text", "rating", "country"],
        },
    )
    duplicate = _dataset(
        31,
        "f" * 64,
        datetime(2026, 12, 2, tzinfo=timezone.utc),
        row_count=4,
        valid_row_count=4,
        invalid_row_count=0,
        mapping={
            "mapping": {"review_text": 0, "rating": 2},
            "available_roles": ["review_text", "rating"],
        },
    )
    db = FakeAnalyticsDB([], [])
    db.execute = lambda statement: FakeResult([representative, duplicate])

    from backend.app.services.analytics import dataset_dashboard

    monkeypatch.setattr(
        dataset_dashboard,
        "get_rating_statistics",
        lambda session, dataset_id: {
            "rating_count": 2,
            "average_rating": 4.25,
        },
    )
    monkeypatch.setattr(
        dataset_dashboard,
        "get_rating_distribution",
        lambda session, dataset_id: {
            "distribution": [
                {"rating": 3.5, "review_count": 1},
                {"rating": 5.0, "review_count": 1},
            ]
        },
    )

    result = dataset_dashboard.get_dataset_dashboard_summary(
        db,
        representative,
    )

    assert result["records"] == {
        "total": 4,
        "valid": 3,
        "invalid": 1,
        "valid_percent": 75.0,
    }
    assert result["ratings"] == {
        "available": True,
        "rated_review_count": 2,
        "average_rating": 4.25,
        "distribution": [
            {"rating": 3.5, "review_count": 1},
            {"rating": 5.0, "review_count": 1},
        ],
    }
    assert result["available_fields"] == {
        "rating": True,
        "product": False,
        "review_date": False,
        "user_id": False,
        "country": True,
        "source": False,
    }
    assert result["content_group"] == {
        "canonical_dataset_id": str(representative.id),
        "import_count": 2,
        "match_type": "sha256",
        "mapping_variants": True,
    }
    assert result["mapping_variants"] is True


def test_recent_imports_have_fixed_limit_and_stable_descending_order():
    timestamp = datetime(2026, 12, 1, tzinfo=timezone.utc)
    datasets = [
        _dataset(
            identifier,
            f"{identifier:064x}",
            timestamp,
            row_count=1,
            valid_row_count=1,
            invalid_row_count=0,
        )
        for identifier in range(1, RECENT_IMPORT_LIMIT + 3)
    ]
    db = FakeAnalyticsDB(datasets, [])

    result = get_global_dataset_overview(db)

    assert len(result["recent_imports"]) == RECENT_IMPORT_LIMIT
    assert [
        item["dataset_id"]
        for item in result["recent_imports"]
    ] == [
        UUID(int=identifier)
        for identifier in range(RECENT_IMPORT_LIMIT + 2, 2, -1)
    ]
