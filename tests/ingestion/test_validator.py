import pandas as pd
import pytest

from backend.app.services.ingestion.validator import validate_reviews


def build_dataframe(records):
    """Create a DataFrame with normalized review records."""
    return pd.DataFrame(
        records,
        columns=[
            "review_text",
            "rating",
            "review_date",
            "raw_data",
            "source_row",
        ],
    )


def test_valid_review_is_accepted():
    df = build_dataframe([
        {
            "review_text": "Producto excelente",
            "rating": 5,
            "review_date": "2026-11-20",
            "raw_data": {"0": "Producto excelente", "1": "5"},
            "source_row": 1,
        }
    ])

    result = validate_reviews(df)

    assert result["summary"]["valid_records"] == 1
    assert result["summary"]["invalid_records"] == 0
    assert result["records"].iloc[0]["validation_status"] == "valid"
    assert result["records"].iloc[0]["rating"] == 5.0


def test_missing_review_text_makes_record_invalid():
    df = build_dataframe([
        {
            "review_text": None,
            "rating": 5,
            "review_date": None,
            "raw_data": {},
            "source_row": 1,
        }
    ])

    result = validate_reviews(df)

    assert result["summary"]["invalid_records"] == 1
    assert result["records"].iloc[0]["validation_status"] == "invalid"
    assert result["records"].iloc[0]["validation_errors"][0]["field"] == "review_text"


@pytest.mark.parametrize(
    "rating",
    ["diez", 0, 6, float("inf"), True],
)
def test_invalid_rating_generates_warning(rating):
    df = build_dataframe([
        {
            "review_text": "Buena experiencia",
            "rating": rating,
            "review_date": None,
            "raw_data": {"1": rating},
            "source_row": 1,
        }
    ])

    result = validate_reviews(df)

    record = result["records"].iloc[0]

    assert record["validation_status"] == "valid"
    assert record["rating"] is None
    assert record["validation_warnings"][0]["field"] == "rating"


def test_invalid_review_date_generates_warning():
    df = build_dataframe([
        {
            "review_text": "Buena experiencia",
            "rating": 4,
            "review_date": "fecha incorrecta",
            "raw_data": {"2": "fecha incorrecta"},
            "source_row": 1,
        }
    ])

    result = validate_reviews(df)

    record = result["records"].iloc[0]

    assert record["validation_status"] == "valid"
    assert record["review_date"] is None
    assert record["validation_warnings"][0]["field"] == "review_date"


@pytest.mark.parametrize(
    "rating",
    [None, float("nan")],
)
def test_missing_optional_fields_are_not_errors(rating):
    df = build_dataframe([
        {
            "review_text": "Buena experiencia",
            "rating": rating,
            "review_date": None,
            "raw_data": {},
            "source_row": 1,
        }
    ])

    result = validate_reviews(df)

    record = result["records"].iloc[0]

    assert record["validation_status"] == "valid"
    assert record["rating"] is None
    assert record["validation_errors"] == []
    assert record["validation_warnings"] == []


def test_raw_data_and_source_row_are_preserved():
    raw_data = {"0": "  Producto excelente  ", "1": "seis"}

    df = build_dataframe([
        {
            "review_text": "  Producto excelente  ",
            "rating": "seis",
            "review_date": None,
            "raw_data": raw_data,
            "source_row": 7,
        }
    ])

    result = validate_reviews(df)

    record = result["records"].iloc[0]

    assert record["review_text"] == "Producto excelente"
    assert record["raw_data"] == raw_data
    assert record["source_row"] == 7


def test_original_dataframe_is_not_modified():
    df = build_dataframe([
        {
            "review_text": "  Producto excelente  ",
            "rating": "seis",
            "review_date": None,
            "raw_data": {"0": "original"},
            "source_row": 1,
        }
    ])

    original = df.copy(deep=True)

    validate_reviews(df)

    pd.testing.assert_frame_equal(df, original)


def test_empty_dataframe_returns_empty_results():
    df = build_dataframe([])

    result = validate_reviews(df)

    assert result["summary"] == {
        "total_records": 0,
        "valid_records": 0,
        "invalid_records": 0,
        "records_with_warnings": 0,
    }

    assert result["records"].empty
    assert result["valid_records"].empty
    assert result["invalid_records"].empty


def test_validation_summary_counts_records_correctly():
    df = build_dataframe([
        {
            "review_text": "Excelente",
            "rating": 5,
            "review_date": None,
            "raw_data": {},
            "source_row": 1,
        },
        {
            "review_text": "Buena calidad",
            "rating": "diez",
            "review_date": None,
            "raw_data": {},
            "source_row": 2,
        },
        {
            "review_text": "   ",
            "rating": 4,
            "review_date": None,
            "raw_data": {},
            "source_row": 3,
        },
    ])

    result = validate_reviews(df)

    assert result["summary"] == {
        "total_records": 3,
        "valid_records": 2,
        "invalid_records": 1,
        "records_with_warnings": 1,
    }
