import pandas as pd


def profile_columns(df: pd.DataFrame) -> list[dict]:
    """
    Generate a basic data profile for every column.

    The original DataFrame is never modified.
    Text columns are conservatively checked for numeric values.
    """

    profiles = []

    total_rows = len(df)

    for position in range(len(df.columns)):
        series = df.iloc[:, position]

        non_null = series.dropna()
        non_null_count = len(non_null)
        null_count = int(series.isna().sum())

        null_percentage = (
            round((null_count / total_rows) * 100, 2)
            if total_rows > 0
            else 0.0
        )

        unique_count = int(series.nunique(dropna=True))

        sample_values = (
            non_null.astype(str)
            .drop_duplicates()
            .head(5)
            .tolist()
        )

        average_length = None

        if (
            pd.api.types.is_object_dtype(series.dtype)
            or pd.api.types.is_string_dtype(series.dtype)
        ):
            if non_null_count > 0:
                average_length = float(
                    round(
                        non_null.astype(str).str.len().mean(),
                        2,
                    )
                )

        # Preserve the original Pandas dtype.
        inferred_dtype = str(series.dtype)

        # Infer a semantic type without modifying original data.
        semantic_type = "text"
        numeric_values = None

        if pd.api.types.is_numeric_dtype(series.dtype):
            semantic_type = "numeric"
            numeric_values = series.dropna()

        elif non_null_count > 0:
            converted = pd.to_numeric(
                non_null.astype(str).str.strip(),
                errors="coerce",
            )

            # Only classify as numeric if every non-null value converts.
            if converted.notna().all():
                semantic_type = "numeric"
                numeric_values = converted

        numeric_statistics = None

        if semantic_type == "numeric":
            numeric_statistics = {
                "min": float(numeric_values.min()),
                "max": float(numeric_values.max()),
                "mean": float(numeric_values.mean()),
                "median": float(numeric_values.median()),
            }

        profiles.append(
            {
                "column_position": position,
                "column_name": str(df.columns[position]),
                "inferred_dtype": inferred_dtype,
                "semantic_type": semantic_type,
                "total_rows": total_rows,
                "non_null_count": non_null_count,
                "null_count": null_count,
                "null_percentage": null_percentage,
                "unique_count": unique_count,
                "sample_values": sample_values,
                "average_length": average_length,
                "numeric_statistics": numeric_statistics,
            }
        )

    return profiles