
import math

import pandas as pd


def _is_missing_or_blank(value) -> bool:
    """
    Check whether a scalar value is missing or contains only whitespace.
    """

    if value is None:
        return True

    if isinstance(value, str):
        return value.strip() == ""

    return bool(pd.isna(value))


def _validate_review_text(value) -> tuple[str | None, str | None]:
    """
    Validate the mandatory review text.

    Returns:
        (normalized_value, error_message)
    """

    if _is_missing_or_blank(value):
        return None, "Review text is missing or empty."

    normalized_text = str(value).strip()

    return normalized_text, None


def _validate_rating(value) -> tuple[float | None, str | None]:
    """
    Validate an optional rating.

    Valid ratings must be numeric and within the range 1 to 5.
    Decimal ratings are accepted.

    Missing values are not considered errors.
    """

    if _is_missing_or_blank(value):
        return None, None

    if isinstance(value, bool):
        return None, "Rating must be numeric, not boolean."

    try:
        rating = float(value)

    except (TypeError, ValueError, OverflowError):
        return None, "Rating is not a valid numeric value."

    if not math.isfinite(rating):
        return None, "Rating must be a finite number."

    if not 1 <= rating <= 5:
        return None, "Rating must be between 1 and 5."

    return rating, None


def _validate_review_date(value) -> tuple[pd.Timestamp | None, str | None]:
    """
    Validate an optional review date.

    Missing values are not considered errors.
    """

    if _is_missing_or_blank(value):
        return None, None

    try:
        parsed_date = pd.to_datetime(
            value,
            errors="coerce",
        )

    except (TypeError, ValueError, OverflowError):
        return None, "Review date could not be parsed."

    if pd.isna(parsed_date):
        return None, "Review date could not be parsed."

    return pd.Timestamp(parsed_date), None


def validate_reviews(df: pd.DataFrame) -> dict:
    """
    Validate normalized review records.

    Invalid review text makes a record invalid.

    Invalid optional fields generate warnings and are set to None.
    Original values remain preserved in raw_data.

    The input DataFrame is never modified.
    """

    required_columns = {
        "review_text",
        "rating",
        "review_date",
        "raw_data",
        "source_row",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required normalized columns: "
            f"{sorted(missing_columns)}"
        )

    records = []

    for _, row in df.iterrows():

        record = row.to_dict()

        errors = []
        warnings = []

        # Validate mandatory review text.
        review_text, review_text_error = _validate_review_text(
            record["review_text"]
        )

        record["review_text"] = review_text

        if review_text_error:
            errors.append(
                {
                    "field": "review_text",
                    "message": review_text_error,
                }
            )

        # Validate optional rating.
        rating, rating_error = _validate_rating(
            record["rating"]
        )

        record["rating"] = rating

        if rating_error:
            warnings.append(
                {
                    "field": "rating",
                    "message": rating_error,
                }
            )

        # Validate optional review date.
        review_date, date_error = _validate_review_date(
            record["review_date"]
        )

        record["review_date"] = review_date

        if date_error:
            warnings.append(
                {
                    "field": "review_date",
                    "message": date_error,
                }
            )

        # A record is invalid only when its review text is invalid.
        record["validation_status"] = (
            "invalid" if errors else "valid"
        )

        record["validation_errors"] = errors
        record["validation_warnings"] = warnings

        records.append(record)

    output_columns = [
        *df.columns,
        "validation_status",
        "validation_errors",
        "validation_warnings",
    ]

    validated_records = pd.DataFrame(
        records,
        columns=output_columns,
    )

    valid_records = validated_records[
        validated_records["validation_status"] == "valid"
    ].copy()

    invalid_records = validated_records[
        validated_records["validation_status"] == "invalid"
    ].copy()

    summary = {
        "total_records": len(validated_records),
        "valid_records": len(valid_records),
        "invalid_records": len(invalid_records),
        "records_with_warnings": (
            int(
                validated_records["validation_warnings"]
                .map(bool)
                .sum()
            )
            if not validated_records.empty
            else 0
        ),
    }

    return {
        "records": validated_records,
        "valid_records": valid_records,
        "invalid_records": invalid_records,
        "summary": summary,
    }
