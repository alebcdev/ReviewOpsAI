import pandas as pd

from backend.app.services.ingestion.mapper import SUPPORTED_ROLES


def _to_python_value(value):
    """
    Convert Pandas and NumPy values into JSON-compatible Python values.

    Missing values are represented as None.
    """

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value


def normalize_dataframe(
    df: pd.DataFrame,
    mapping: dict,
) -> pd.DataFrame:
    """
    Transform an original DataFrame into the internal ReviewOps AI schema.

    The original DataFrame is never modified.

    All original columns and values are preserved in raw_data,
    using their original column positions as keys.

    source_row represents the 1-based ordinal of the data record.
    """

    # Validate mapping roles.
    unknown_roles = set(mapping) - set(SUPPORTED_ROLES)

    if unknown_roles:
        raise ValueError(
            f"Unsupported mapping roles: {sorted(unknown_roles)}"
        )

    # Complete the mapping with optional roles set to None.
    complete_mapping = {
        role: mapping.get(role)
        for role in SUPPORTED_ROLES
    }

    # Review text is mandatory.
    if complete_mapping["review_text"] is None:
        raise ValueError(
            "A review_text column must be assigned."
        )

    # Validate column positions.
    for role, position in complete_mapping.items():

        if position is None:
            continue

        if (
            not isinstance(position, int)
            or isinstance(position, bool)
        ):
            raise ValueError(
                f"Invalid column position for role '{role}'."
            )

        if position < 0 or position >= len(df.columns):
            raise ValueError(
                f"Column position {position} for role '{role}' "
                "does not exist."
            )

    # Ensure that one column is not assigned to multiple roles.
    assigned_positions = {}

    for role, position in complete_mapping.items():

        if position is None:
            continue

        if position in assigned_positions:
            previous_role = assigned_positions[position]

            raise ValueError(
                f"Column position {position} is assigned to both "
                f"'{previous_role}' and '{role}'."
            )

        assigned_positions[position] = role

    normalized_records = []

    # Process records by position, not by column name.
    for row_position in range(len(df)):

        original_row = df.iloc[row_position]

        # Preserve every original column, including duplicates.
        raw_data = {
            str(column_position): _to_python_value(value)
            for column_position, value in enumerate(original_row)
        }

        normalized_record = {
            role: (
                _to_python_value(
                    original_row.iloc[position]
                )
                if position is not None
                else None
            )
            for role, position in complete_mapping.items()
        }

        normalized_record["raw_data"] = raw_data

        # 1-based ordinal of the original data record.
        normalized_record["source_row"] = row_position + 1

        normalized_records.append(normalized_record)

    return pd.DataFrame(
        normalized_records,
        columns=[
            *SUPPORTED_ROLES,
            "raw_data",
            "source_row",
        ],
    )