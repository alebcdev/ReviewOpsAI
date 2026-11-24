from pathlib import Path

import pandas as pd

from backend.app.services.ingestion.inspector import inspect_csv
from backend.app.services.ingestion.loader import load_csv
from backend.app.services.ingestion.profiler import profile_columns
from backend.app.services.ingestion.role_detector import detect_column_roles
from backend.app.services.ingestion.mapper import (
    apply_manual_mapping,
    build_column_mapping,
    build_mapping_details,
)
from backend.app.services.ingestion.normalizer import normalize_dataframe
from backend.app.services.ingestion.validator import validate_reviews


def _to_python_value(value):
    """
    Convert Pandas and NumPy values into JSON-compatible Python values.
    """

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if hasattr(value, "item"):
        value = value.item()

    return value


def _build_preview(df: pd.DataFrame, limit: int = 5) -> dict:
    """
    Build a preview preserving column positions and duplicate names.
    """

    columns = [
        {
            "position": position,
            "name": str(column_name),
        }
        for position, column_name in enumerate(df.columns)
    ]

    rows = [
        [
            _to_python_value(value)
            for value in df.iloc[row_position].tolist()
        ]
        for row_position in range(min(len(df), limit))
    ]

    return {
        "columns": columns,
        "rows": rows,
    }


def prepare_ingestion(file_path: str | Path) -> dict:
    """
    Inspect, load and analyze a CSV file before importing its reviews.

    The returned DataFrame remains in memory for the confirmation phase.
    """

    metadata = inspect_csv(file_path)

    df = load_csv(file_path, metadata)

    profiles = profile_columns(df)

    detections = detect_column_roles(profiles)

    automatic_mapping = build_column_mapping(detections)

    mapping_details = build_mapping_details(
        detections,
        automatic_mapping,
    )

    return {
        "metadata": metadata,
        "profiles": profiles,
        "detections": detections,
        "mapping_details": mapping_details,
        "preview": _build_preview(df),
        "dataframe": df,
    }


def confirm_ingestion(
    preview: dict,
    manual_corrections: dict | None = None,
) -> dict:
    """
    Apply the confirmed mapping, normalize and validate the reviews.

    Manual corrections override automatic assignments.
    """

    if not isinstance(preview, dict):
        raise ValueError("Invalid ingestion preview.")

    required_keys = (
        "dataframe",
        "detections",
        "mapping_details",
    )

    missing_keys = [
        key for key in required_keys if key not in preview
    ]

    if missing_keys:
        raise ValueError(
            f"Incomplete ingestion preview: {missing_keys}"
        )

    df = preview["dataframe"]
    detections = preview["detections"]
    mapping_details = preview["mapping_details"]

    if not isinstance(df, pd.DataFrame):
        raise ValueError("The ingestion preview has no valid DataFrame.")

    if not isinstance(manual_corrections, (dict, type(None))):
        raise ValueError("Manual corrections must be a dictionary.")

    automatic_mapping = mapping_details.get("mapping")

    if not isinstance(automatic_mapping, dict):
        raise ValueError("The automatic column mapping is invalid.")

    corrections = manual_corrections or {}

    final_mapping = apply_manual_mapping(
        detections=detections,
        automatic_mapping=automatic_mapping,
        manual_corrections=corrections,
    )

    final_mapping_details = build_mapping_details(
        detections,
        final_mapping,
    )

    normalized_df = normalize_dataframe(
        df,
        final_mapping,
    )

    validation_result = validate_reviews(normalized_df)

    return {
        "mapping_details": final_mapping_details,
        "records": validation_result["records"],
        "valid_records": validation_result["valid_records"],
        "invalid_records": validation_result["invalid_records"],
        "summary": validation_result["summary"],
    }
