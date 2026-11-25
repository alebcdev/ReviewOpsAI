from datetime import datetime
from pathlib import Path
from uuid import UUID

import pandas as pd
from sqlalchemy.orm import Session

from backend.app.db.models import Dataset, Review

from decimal import Decimal

def _to_python_datetime(value):
    """Convert Pandas timestamps into Python datetime objects."""

    if value is None or pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if isinstance(value, datetime):
        return value

    raise ValueError("Invalid review date value.")


def _to_decimal(value):
    """Convert numeric ratings into Decimal-compatible values."""

    if value is None or pd.isna(value):
        return None

    return Decimal(str(value))


def persist_ingestion(
    db: Session,
    *,
    filename: str,
    file_hash: str,
    ingestion: dict,
    csv_metadata: dict,
    original_columns: list,
    column_profile: list,
) -> Dataset:
    """
    Persist a confirmed ingestion and its valid reviews.

    Dataset and reviews are saved in a single transaction.
    """

    if not isinstance(ingestion, dict):
        raise ValueError("Invalid ingestion result.")

    valid_records = ingestion.get("valid_records")

    if not isinstance(valid_records, pd.DataFrame):
        raise ValueError("Valid records must be a DataFrame.")

    mapping_details = ingestion.get("mapping_details")

    if not isinstance(mapping_details, dict):
        raise ValueError("Invalid mapping details.")

    summary = ingestion.get("summary")

    if not isinstance(summary, dict):
        raise ValueError("Invalid ingestion summary.")

    required_summary_fields = (
        "total_records",
        "valid_records",
        "invalid_records",
    )

    if any(field not in summary for field in required_summary_fields):
        raise ValueError("Incomplete ingestion summary.")

    if not filename or not file_hash:
        raise ValueError("Filename and file hash are required.")

    dataset = Dataset(
        filename=filename,
        file_hash=file_hash,
        status="completed",
        row_count=int(summary["total_records"]),
        valid_row_count=int(summary["valid_records"]),
        invalid_row_count=int(summary["invalid_records"]),
        original_columns=original_columns,
        column_mapping=mapping_details,
        column_profile=column_profile,
        csv_metadata=csv_metadata,
    )

    try:
        for record in valid_records.to_dict(orient="records"):
            review = Review(
                review_text=record["review_text"],
                rating=_to_decimal(record.get("rating")),
                review_date=_to_python_datetime(
                    record.get("review_date")
                ),
                product=record.get("product"),
                user_id=record.get("user_id"),
                country=record.get("country"),
                source=record.get("source"),
                raw_data=record["raw_data"],
                source_row=int(record["source_row"]),
            )

            dataset.reviews.append(review)

        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        return dataset

    except Exception:
        db.rollback()
        raise