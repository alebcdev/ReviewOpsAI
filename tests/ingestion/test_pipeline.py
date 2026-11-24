from pathlib import Path

import pandas as pd
import pytest

from backend.app.services.ingestion.pipeline import (
    _build_preview,
    confirm_ingestion,
    prepare_ingestion,
)


SAMPLE_FILE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "samples"
    / "test_reviews.csv"
)


def test_prepare_ingestion_returns_expected_structure():
    result = prepare_ingestion(SAMPLE_FILE)

    assert "metadata" in result
    assert "profiles" in result
    assert "detections" in result
    assert "mapping_details" in result
    assert "preview" in result
    assert "dataframe" in result

    assert result["metadata"]["filename"] == "test_reviews.csv"
    assert result["metadata"]["row_count"] == 3

    assert result["mapping_details"]["mapping"]["review_text"] == 0
    assert result["mapping_details"]["mapping"]["product"] == 1
    assert result["mapping_details"]["mapping"]["rating"] == 2

    assert len(result["preview"]["rows"]) == 3


def test_build_preview_preserves_duplicate_column_names():
    df = pd.DataFrame(
        [
            ["Primera reseña", "Segunda columna"],
            ["Otra reseña", "Otro valor"],
        ],
        columns=["comentario", "comentario"],
    )

    preview = _build_preview(df)

    assert preview["columns"] == [
        {"position": 0, "name": "comentario"},
        {"position": 1, "name": "comentario"},
    ]

    assert preview["rows"][0] == [
        "Primera reseña",
        "Segunda columna",
    ]


def test_confirm_ingestion_uses_automatic_mapping():
    preview = prepare_ingestion(SAMPLE_FILE)

    result = confirm_ingestion(preview)

    assert result["summary"]["total_records"] == 3
    assert result["summary"]["valid_records"] == 3
    assert result["summary"]["invalid_records"] == 0

    assert result["records"].iloc[0]["review_text"] == "Excelente producto"
    assert result["records"].iloc[0]["product"] == "Producto A"
    assert result["records"].iloc[0]["rating"] == 5.0


def test_manual_corrections_override_automatic_mapping():
    preview = prepare_ingestion(SAMPLE_FILE)

    corrections = {
        "review_text": 1,
        "product": 0,
        "rating": 2,
    }

    result = confirm_ingestion(preview, corrections)

    assert result["mapping_details"]["mapping"]["review_text"] == 1
    assert result["mapping_details"]["mapping"]["product"] == 0

    assert result["records"].iloc[0]["review_text"] == "Producto A"
    assert result["records"].iloc[0]["product"] == "Excelente producto"


def test_confirm_rejects_preview_without_review_text_mapping(tmp_path):
    csv_file = tmp_path / "numeric_reviews.csv"

    csv_file.write_text(
        "codigo;cantidad\n1;2\n3;4\n",
        encoding="utf-8",
    )

    preview = prepare_ingestion(csv_file)

    assert preview["mapping_details"]["mapping"]["review_text"] is None

    with pytest.raises(ValueError):
        confirm_ingestion(preview)


def test_confirm_rejects_manual_mapping_with_duplicate_positions():
    preview = prepare_ingestion(SAMPLE_FILE)

    corrections = {
        "review_text": 0,
        "product": 0,
    }

    with pytest.raises(ValueError):
        confirm_ingestion(preview, corrections)


def test_confirm_rejects_non_dictionary_preview():
    with pytest.raises(ValueError):
        confirm_ingestion(None)


def test_confirm_rejects_incomplete_preview():
    with pytest.raises(ValueError):
        confirm_ingestion({})


def test_confirm_rejects_preview_without_valid_dataframe():
    preview = {
        "dataframe": "not a dataframe",
        "detections": [],
        "mapping_details": {
            "mapping": {},
        },
    }

    with pytest.raises(ValueError):
        confirm_ingestion(preview)


def test_confirm_ingestion_does_not_modify_original_dataframe():
    preview = prepare_ingestion(SAMPLE_FILE)

    original_df = preview["dataframe"].copy(deep=True)

    confirm_ingestion(
        preview,
        {
            "review_text": 0,
            "product": 1,
            "rating": 2,
        },
    )

    pd.testing.assert_frame_equal(
        preview["dataframe"],
        original_df,
    )