import json
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.db.models import Dataset, Review
from backend.app.services.analytics.review_tools import (
    get_rating_distribution,
    get_rating_statistics,
)


RECENT_IMPORT_LIMIT = 10


def _mapping_signature(mapping: dict | None) -> str:
    """Serialize a mapping consistently regardless of object key order."""

    mapping = mapping or {}
    assignments = mapping.get("mapping", mapping)
    return json.dumps(
        assignments,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def _utc_date(value: datetime) -> date:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).date()


def _dataset_fields(dataset, content_group=None):
    return {
        "dataset_id": dataset.id,
        "filename": dataset.filename,
        "created_at": dataset.created_at,
        "row_count": dataset.row_count,
        "valid_row_count": dataset.valid_row_count,
        "invalid_row_count": dataset.invalid_row_count,
        "status": dataset.status,
        "content_group": content_group,
    }


def _completed_content_groups(datasets):
    datasets_by_hash = defaultdict(list)

    for dataset in datasets:
        if dataset.status == "completed":
            datasets_by_hash[dataset.file_hash].append(dataset)

    groups = {}
    representatives = {}

    for file_hash, imports in datasets_by_hash.items():
        representative = min(
            imports,
            key=lambda dataset: (dataset.created_at, dataset.id.int),
        )
        representatives[file_hash] = representative

        if len(imports) < 2:
            continue

        signatures = {
            _mapping_signature(dataset.column_mapping)
            for dataset in imports
        }
        groups[file_hash] = {
            "canonical_dataset_id": str(representative.id),
            "import_count": len(imports),
            "match_type": "sha256",
            "mapping_variants": len(signatures) > 1,
        }

    return representatives, groups


def content_groups_for_datasets(datasets):
    """Return duplicate group metadata keyed by exact content hash."""

    _, groups = _completed_content_groups(datasets)
    return groups


def get_global_dataset_overview(db: Session) -> dict:
    """Calculate global deterministic metrics from completed datasets."""

    statement = select(
        Dataset.id,
        Dataset.file_hash,
        Dataset.created_at,
        Dataset.filename,
        Dataset.status,
        Dataset.row_count,
        Dataset.valid_row_count,
        Dataset.invalid_row_count,
        Dataset.column_mapping,
    ).where(Dataset.status == "completed")
    completed_datasets = db.execute(statement).all()

    representatives, duplicate_groups = _completed_content_groups(
        completed_datasets
    )
    representative_datasets = list(representatives.values())

    import_count = len(completed_datasets)
    unique_content_count = len(representatives)
    total_records = sum(
        dataset.row_count for dataset in representative_datasets
    )
    valid_records = sum(
        dataset.valid_row_count for dataset in representative_datasets
    )
    invalid_records = sum(
        dataset.invalid_row_count for dataset in representative_datasets
    )

    imports_by_period = defaultdict(
        lambda: {"import_count": 0, "unique_content_count": 0}
    )
    for dataset in completed_datasets:
        period = _utc_date(dataset.created_at).isoformat()
        imports_by_period[period]["import_count"] += 1

    for dataset in representative_datasets:
        period = _utc_date(dataset.created_at).isoformat()
        imports_by_period[period]["unique_content_count"] += 1

    imports_over_time = [
        {
            "period": period,
            **counts,
        }
        for period, counts in sorted(imports_by_period.items())
    ]

    recent_imports = sorted(
        completed_datasets,
        key=lambda dataset: (dataset.created_at, dataset.id.int),
        reverse=True,
    )[:RECENT_IMPORT_LIMIT]

    distribution = []
    rated_review_count = 0
    weighted_rating_total = Decimal(0)

    if representative_datasets:
        representative_ids = [
            dataset.id
            for dataset in representative_datasets
        ]
        rating_statement = (
            select(
                Review.rating.label("rating"),
                func.count(Review.id).label("review_count"),
            )
            .where(
                Review.dataset_id.in_(representative_ids),
                Review.rating.is_not(None),
            )
            .group_by(Review.rating)
            .order_by(Review.rating)
        )

        for rating, count in db.execute(rating_statement).all():
            count = int(count)
            rated_review_count += count
            weighted_rating_total += Decimal(rating) * count
            distribution.append(
                {
                    "rating": float(rating),
                    "review_count": count,
                }
            )

    average_rating = (
        float(weighted_rating_total / rated_review_count)
        if rated_review_count
        else None
    )
    row_percent = (
        valid_records / total_records * 100
        if total_records
        else 0.0
    )
    mapping_variant_group_count = sum(
        group["mapping_variants"]
        for group in duplicate_groups.values()
    )

    return {
        "imports": {
            "import_count": import_count,
            "unique_content_count": unique_content_count,
            "duplicate_import_count": import_count - unique_content_count,
            "mapping_variant_group_count": mapping_variant_group_count,
        },
        "records": {
            "total": total_records,
            "valid": valid_records,
            "invalid": invalid_records,
            "valid_percent": row_percent,
        },
        "ratings": {
            "available": rated_review_count > 0,
            "rated_review_count": rated_review_count,
            "average_rating": average_rating,
            "distribution": distribution,
        },
        "imports_over_time": imports_over_time,
        "recent_imports": [
            _dataset_fields(
                dataset,
                duplicate_groups.get(dataset.file_hash),
            )
            for dataset in recent_imports
        ],
    }


def get_dataset_dashboard_summary(db: Session, dataset: Dataset) -> dict:
    """Build the metrics and content group for one completed dataset."""

    mapping_details = dataset.column_mapping or {}
    roles = mapping_details.get("available_roles", [])
    if not isinstance(roles, list):
        roles = []

    has_rating_role = "rating" in roles
    if has_rating_role:
        rating_stats = get_rating_statistics(db, dataset.id)
        rating_distribution = get_rating_distribution(db, dataset.id)
        rated_review_count = rating_stats["rating_count"]
        average_rating = rating_stats["average_rating"]
        distribution = rating_distribution["distribution"]
    else:
        rated_review_count = 0
        average_rating = None
        distribution = []

    group_statement = (
        select(
            Dataset.id,
            Dataset.file_hash,
            Dataset.created_at,
            Dataset.status,
            Dataset.column_mapping,
        )
        .where(
            Dataset.file_hash == dataset.file_hash,
            Dataset.status == "completed",
        )
    )
    group_imports = db.execute(group_statement).all()
    representatives, duplicate_groups = _completed_content_groups(
        group_imports
    )
    content_group = duplicate_groups.get(dataset.file_hash)
    if content_group is not None:
        canonical_id = representatives[dataset.file_hash].id
    else:
        canonical_id = None

    total_records = dataset.row_count
    valid_records = dataset.valid_row_count
    valid_percent = (
        valid_records / total_records * 100
        if total_records
        else 0.0
    )

    return {
        "dataset_id": dataset.id,
        "filename": dataset.filename,
        "created_at": dataset.created_at,
        "status": dataset.status,
        "records": {
            "total": total_records,
            "valid": valid_records,
            "invalid": dataset.invalid_row_count,
            "valid_percent": valid_percent,
        },
        "ratings": {
            "available": rated_review_count > 0,
            "rated_review_count": rated_review_count,
            "average_rating": average_rating,
            "distribution": distribution,
        },
        "available_fields": {
            role: role in roles
            for role in (
                "rating",
                "product",
                "review_date",
                "user_id",
                "country",
                "source",
            )
        },
        "content_group": (
            {
                **content_group,
                "canonical_dataset_id": str(canonical_id),
            }
            if content_group is not None
            else None
        ),
        "mapping_variants": (
            content_group["mapping_variants"]
            if content_group is not None
            else False
        ),
    }
