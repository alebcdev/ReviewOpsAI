import io
import csv
from pathlib import Path


def _detect_encoding(file_path: Path) -> str:
    """
    Detect the file encoding using a small sample.

    UTF-8 is preferred. Windows-1252 is used as a fallback.
    """

    with file_path.open("rb") as file:
        sample = file.read(64_000)

    if not sample:
        raise ValueError("The CSV file is empty.")

    for encoding in ("utf-8-sig", "cp1252"):
        try:
            sample.decode(encoding)
            return encoding
        except UnicodeDecodeError:
            continue

    raise ValueError("Unable to detect a supported file encoding.")


def _detect_delimiter(sample: str) -> str:
    """
    Detect the CSV delimiter using Sniffer first,
    with a structural fallback when Sniffer fails.

    Ambiguous fallback results require user confirmation.
    """

    candidates = ",;\t|"

    try:
        dialect = csv.Sniffer().sniff(
            sample,
            delimiters=candidates,
        )
        return dialect.delimiter

    except csv.Error:
        pass

    scores = {}

    for delimiter in candidates:
        try:
            reader = csv.reader(
                io.StringIO(sample),
                delimiter=delimiter,
            )

            rows = [
                row
                for row in reader
                if row and any(value.strip() for value in row)
            ]

            if not rows:
                continue

            column_counts = [len(row) for row in rows]

            if min(column_counts) < 2:
                continue

            most_common_count = max(
                set(column_counts),
                key=column_counts.count,
            )

            consistency = (
                column_counts.count(most_common_count)
                / len(column_counts)
            )

            average_columns = sum(column_counts) / len(column_counts)

            scores[delimiter] = (
                consistency,
                average_columns,
            )

        except csv.Error:
            continue

    if not scores:
        raise ValueError(
            "Unable to detect the CSV delimiter. "
            "The file may use an unsupported delimiter "
            "or have an inconsistent structure."
        )

    best_score = max(scores.values())

    best_delimiters = [
        delimiter
        for delimiter, score in scores.items()
        if score == best_score
    ]

    if len(best_delimiters) > 1:
        raise ValueError(
            "Ambiguous CSV delimiter. "
            "User confirmation is required."
        )

    return best_delimiters[0]

def _detect_header(sample: str) -> tuple[bool, list[str]]:
    """
    Estimate whether the first row contains column names.

    Header detection is heuristic and may require user confirmation.
    """

    warnings = []

    try:
        has_header = csv.Sniffer().has_header(sample)
        return has_header, warnings

    except csv.Error:
        warnings.append(
            "Header detection was inconclusive. "
            "User confirmation may be required."
        )
        return False, warnings


def inspect_csv(file_path: str | Path) -> dict:
    """
    Inspect the basic structure of a CSV without modifying it.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path}"
        )

    if not file_path.is_file():
        raise ValueError("The provided path is not a file.")

    encoding = _detect_encoding(file_path)

    with file_path.open(
        "r",
        encoding=encoding,
        newline="",
    ) as file:
        sample = file.read(64_000)

    if not sample.strip():
        raise ValueError("The CSV file contains no data.")

    delimiter = _detect_delimiter(sample)

    has_header, warnings = _detect_header(sample)

    row_count = 0
    original_columns = []
    column_count = 0

    with file_path.open(
        "r",
        encoding=encoding,
        newline="",
    ) as file:

        reader = csv.reader(file, delimiter=delimiter)

        first_row = next(reader, None)

        if first_row is None:
            raise ValueError("The CSV file contains no records.")

        column_count = len(first_row)

        if has_header:
            original_columns = first_row

        else:
            row_count = 1

        for row in reader:
            if not row or all(not value.strip() for value in row):
                continue

            row_count += 1

    return {
        "filename": file_path.name,
        "encoding": encoding,
        "delimiter": delimiter,
        "has_header": has_header,
        "original_columns": original_columns,
        "column_count": column_count,
        "row_count": row_count,
        "warnings": warnings,
    }