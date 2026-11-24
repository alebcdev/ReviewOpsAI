from pathlib import Path

import pandas as pd


def load_csv(file_path: str | Path, metadata: dict) -> pd.DataFrame:
    """
    Load a CSV file using the metadata detected by inspect_csv().

    Args:
        file_path: Path to the original CSV file.
        metadata: Metadata returned by inspect_csv().

    Returns:
        A pandas DataFrame containing the CSV data.

    Raises:
        ValueError: If required metadata is missing or invalid.
        pd.errors.ParserError: If the CSV structure is malformed.
        FileNotFoundError: If the file does not exist.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    required_metadata = ("encoding", "delimiter", "has_header")

    missing_metadata = [
        key for key in required_metadata if key not in metadata
    ]

    if missing_metadata:
        raise ValueError(
            f"Missing required CSV metadata: {missing_metadata}"
        )

    encoding = metadata["encoding"]
    delimiter = metadata["delimiter"]
    has_header = metadata["has_header"]

    if not isinstance(encoding, str) or not encoding:
        raise ValueError("Invalid CSV encoding metadata.")

    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise ValueError("Invalid CSV delimiter metadata.")

    if not isinstance(has_header, bool):
        raise ValueError("Invalid CSV header metadata.")

    original_columns = metadata.get("original_columns", [])

    try:
        df = pd.read_csv(
            path,
            encoding=encoding,
            sep=delimiter,
            header=0 if has_header else None,
            dtype=object,
            keep_default_na=False,
            na_values=[""],
            skip_blank_lines=True,
            on_bad_lines="error",
        )
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The CSV file contains no readable data.") from exc

    if has_header and original_columns:
        if len(original_columns) != len(df.columns):
            raise ValueError(
                "The number of original columns does not match "
                "the loaded DataFrame."
            )

        df.columns = original_columns

    expected_columns = metadata.get("column_count")

    if expected_columns is not None and len(df.columns) != expected_columns:
        raise ValueError(
            f"Expected {expected_columns} columns, "
            f"but loaded {len(df.columns)}."
        )

    return df