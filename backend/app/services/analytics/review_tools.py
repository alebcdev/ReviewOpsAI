from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.app.db.models import Dataset, Review


def _get_dataset(db: Session, dataset_id: str | UUID) -> Dataset:
    """Retrieve a dataset or raise a clear error."""

    try:
        parsed_id = UUID(str(dataset_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid dataset ID.") from exc

    dataset = db.get(Dataset, parsed_id)

    if dataset is None:
        raise ValueError("Dataset not found.")

    if dataset.status != "completed":
        raise ValueError("Dataset is not available for analysis.")

    return dataset


def _get_available_roles(dataset: Dataset) -> set[str]:
    """Return the roles available in the confirmed column mapping."""

    mapping_details = dataset.column_mapping or {}
    roles = mapping_details.get("available_roles", [])

    if not isinstance(roles, list):
        return set()

    return set(roles)


def _require_role(dataset: Dataset, role: str) -> None:
    """Ensure the dataset contains a required analytical role."""

    if role not in _get_available_roles(dataset):
        raise ValueError(
            f"This dataset does not contain the '{role}' field."
        )


def get_dataset_info(db: Session, dataset_id: str | UUID) -> dict:
    """Return dataset metadata and available analytical capabilities."""

    dataset = _get_dataset(db, dataset_id)
    available_roles = sorted(_get_available_roles(dataset))

    return {
        "dataset_id": str(dataset.id),
        "filename": dataset.filename,
        "status": dataset.status,
        "row_count": dataset.row_count,
        "valid_row_count": dataset.valid_row_count,
        "invalid_row_count": dataset.invalid_row_count,
        "available_roles": available_roles,
        "capabilities": {
            "review_text": "review_text" in available_roles,
            "rating_statistics": "rating" in available_roles,
            "product_analysis": "product" in available_roles,
            "date_analysis": "review_date" in available_roles,
            "country_analysis": "country" in available_roles,
            "source_analysis": "source" in available_roles,
        },
    }


def get_review_count(db: Session, dataset_id: str | UUID) -> dict:
    """Count valid reviews stored for a dataset."""

    dataset = _get_dataset(db, dataset_id)

    count = db.scalar(
        select(func.count())
        .select_from(Review)
        .where(Review.dataset_id == dataset.id)
    )

    return {
        "dataset_id": str(dataset.id),
        "review_count": int(count or 0),
    }


def get_rating_statistics(db: Session, dataset_id: str | UUID) -> dict:
    """Calculate rating count, average, minimum and maximum."""

    dataset = _get_dataset(db, dataset_id)
    _require_role(dataset, "rating")

    statement = select(
        func.count(Review.rating).label("rating_count"),
        func.avg(Review.rating).label("average"),
        func.min(Review.rating).label("minimum"),
        func.max(Review.rating).label("maximum"),
    ).where(
        Review.dataset_id == dataset.id,
        Review.rating.is_not(None),
    )

    result = db.execute(statement).one()

    return {
        "dataset_id": str(dataset.id),
        "rating_count": int(result.rating_count or 0),
        "average_rating": (
            float(result.average) if result.average is not None else None
        ),
        "minimum_rating": (
            float(result.minimum) if result.minimum is not None else None
        ),
        "maximum_rating": (
            float(result.maximum) if result.maximum is not None else None
        ),
    }


def get_rating_distribution(
    db: Session,
    dataset_id: str | UUID,
) -> dict:
    """Return the number of reviews for each rating value."""

    dataset = _get_dataset(db, dataset_id)
    _require_role(dataset, "rating")

    statement = (
        select(
            Review.rating,
            func.count(Review.id).label("review_count"),
        )
        .where(
            Review.dataset_id == dataset.id,
            Review.rating.is_not(None),
        )
        .group_by(Review.rating)
        .order_by(Review.rating)
    )

    results = db.execute(statement).all()

    distribution = [
        {
            "rating": float(rating),
            "review_count": int(count),
        }
        for rating, count in results
    ]

    return {
        "dataset_id": str(dataset.id),
        "distribution": distribution,
    }


def get_reviews(
    db: Session,
    dataset_id: str | UUID,
    limit: int = 10,
    offset: int = 0,
) -> dict:
    """Retrieve a limited page of reviews from a dataset."""

    dataset = _get_dataset(db, dataset_id)

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not isinstance(offset, int) or isinstance(offset, bool):
        raise ValueError("Offset must be an integer.")

    if limit < 1 or limit > 100:
        raise ValueError("Limit must be between 1 and 100.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    available_roles = _get_available_roles(dataset)

    statement = (
        select(Review)
        .where(Review.dataset_id == dataset.id)
        .order_by(Review.source_row)
        .offset(offset)
        .limit(limit)
    )

    reviews = db.scalars(statement).all()

    records = []

    for review in reviews:
        record = {
            "review_text": review.review_text,
            "source_row": review.source_row,
        }

        if "rating" in available_roles:
            record["rating"] = (
                float(review.rating) if review.rating is not None else None
            )

        if "review_date" in available_roles:
            record["review_date"] = (
                review.review_date.isoformat()
                if review.review_date is not None
                else None
            )

        if "product" in available_roles:
            record["product"] = review.product

        if "country" in available_roles:
            record["country"] = review.country

        if "source" in available_roles:
            record["source"] = review.source

        records.append(record)

    return {
        "dataset_id": str(dataset.id),
        "count": len(records),
        "limit": limit,
        "offset": offset,
        "reviews": records,
    }