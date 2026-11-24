from pathlib import Path

import pandas as pd
import pytest

from backend.app.services.ingestion.inspector import inspect_csv
from backend.app.services.ingestion.loader import load_csv


SAMPLES_DIR = Path("data/samples")


@pytest.mark.parametrize(
    ("filename", "expected_shape"),
    [
        ("test_encoding.csv", (2, 3)),
        ("test_no_header.csv", (3, 3)),
        ("test_pipe.csv", (2, 3)),
        ("test_reviews.csv", (3, 3)),
        ("test_tab.csv", (2, 3)),
    ],
)
def test_load_csv_sample_files(filename, expected_shape):
    file_path = SAMPLES_DIR / filename

    metadata = inspect_csv(file_path)
    df = load_csv(file_path, metadata)

    assert isinstance(df, pd.DataFrame)
    assert df.shape == expected_shape


def test_load_csv_without_header_uses_numeric_columns():
    file_path = SAMPLES_DIR / "test_no_header.csv"

    metadata = inspect_csv(file_path)
    df = load_csv(file_path, metadata)

    assert list(df.columns) == [0, 1, 2]
    assert df.iloc[0, 0] == "Excelente producto"


def test_load_csv_preserves_original_column_names():
    file_path = SAMPLES_DIR / "test_encoding.csv"

    metadata = inspect_csv(file_path)
    df = load_csv(file_path, metadata)

    assert list(df.columns) == ["comentario", "país", "producto"]


def test_load_csv_preserves_leading_zeros(tmp_path):
    file_path = tmp_path / "leading_zeros.csv"
    file_path.write_text(
        "review_text;user_id\nExcelente;00125\n",
        encoding="utf-8",
    )

    metadata = {
        "encoding": "utf-8",
        "delimiter": ";",
        "has_header": True,
        "original_columns": ["review_text", "user_id"],
        "column_count": 2,
    }

    df = load_csv(file_path, metadata)

    assert df.loc[0, "user_id"] == "00125"


def test_load_csv_preserves_literal_na(tmp_path):
    file_path = tmp_path / "literal_na.csv"
    file_path.write_text(
        "review_text;country\nExcelente;NA\n",
        encoding="utf-8",
    )

    metadata = {
        "encoding": "utf-8",
        "delimiter": ";",
        "has_header": True,
        "original_columns": ["review_text", "country"],
        "column_count": 2,
    }

    df = load_csv(file_path, metadata)

    assert df.loc[0, "country"] == "NA"


def test_load_csv_restores_duplicate_column_names(tmp_path):
    file_path = tmp_path / "duplicate_columns.csv"
    file_path.write_text(
        "review_text;rating;rating\nExcelente;5;4\n",
        encoding="utf-8",
    )

    metadata = {
        "encoding": "utf-8",
        "delimiter": ";",
        "has_header": True,
        "original_columns": ["review_text", "rating", "rating"],
        "column_count": 3,
    }

    df = load_csv(file_path, metadata)

    assert list(df.columns) == ["review_text", "rating", "rating"]
    assert df.iloc[0, 1] == "5"
    assert df.iloc[0, 2] == "4"


def test_load_csv_raises_error_when_file_does_not_exist():
    metadata = {
        "encoding": "utf-8",
        "delimiter": ",",
        "has_header": True,
    }

    with pytest.raises(FileNotFoundError):
        load_csv("data/samples/nonexistent.csv", metadata)


def test_load_csv_raises_error_when_metadata_is_missing():
    with pytest.raises(ValueError, match="Missing required CSV metadata"):
        load_csv(
            SAMPLES_DIR / "test_reviews.csv",
            {"encoding": "utf-8"},
        )


def test_load_csv_raises_error_for_invalid_delimiter():
    metadata = {
        "encoding": "utf-8",
        "delimiter": ";;",
        "has_header": True,
    }

    with pytest.raises(ValueError, match="Invalid CSV delimiter"):
        load_csv(SAMPLES_DIR / "test_reviews.csv", metadata)


def test_load_csv_raises_error_when_column_count_differs(tmp_path):
    file_path = tmp_path / "columns.csv"
    file_path.write_text(
        "review_text;rating\nExcelente;5\n",
        encoding="utf-8",
    )

    metadata = {
        "encoding": "utf-8",
        "delimiter": ";",
        "has_header": True,
        "original_columns": ["review_text", "rating"],
        "column_count": 3,
    }

    with pytest.raises(ValueError, match="Expected 3 columns"):
        load_csv(file_path, metadata)