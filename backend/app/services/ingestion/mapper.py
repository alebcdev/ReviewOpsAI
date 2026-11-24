from collections import defaultdict


SUPPORTED_ROLES = (
    "review_text",
    "rating",
    "product",
    "review_date",
    "user_id",
    "country",
    "source",
)


def build_column_mapping(detections: list[dict]) -> dict:
    """
    Build a proposed mapping from detected column roles.

    Conflicting roles are not automatically assigned.
    """

    mapping = {
        role: None
        for role in SUPPORTED_ROLES
    }

    role_candidates = defaultdict(list)

    for detection in detections:
        role = detection["suggested_role"]

        if role not in SUPPORTED_ROLES:
            continue

        role_candidates[role].append(detection)

    for role, candidates in role_candidates.items():
        if len(candidates) != 1:
            continue

        candidate = candidates[0]

        if candidate["has_conflict"]:
            continue

        mapping[role] = candidate["column_position"]

    return mapping


def apply_manual_mapping(
    detections: list[dict],
    automatic_mapping: dict,
    manual_corrections: dict,
) -> dict:
    """
    Apply user corrections to an automatic column mapping.

    Manual corrections override automatic assignments.
    A column cannot be assigned to multiple roles.
    The review_text role is mandatory.
    """

    unknown_roles = (
        set(automatic_mapping) | set(manual_corrections)
    ) - set(SUPPORTED_ROLES)

    if unknown_roles:
        raise ValueError(
            f"Unsupported mapping roles: {sorted(unknown_roles)}"
        )

    valid_positions = {
        detection["column_position"]
        for detection in detections
    }

    # Validate automatic mapping before applying corrections.
    for role, position in automatic_mapping.items():
        if position is not None and position not in valid_positions:
            raise ValueError(
                f"Column position {position} for role '{role}' "
                "does not exist."
            )

    mapping = {
        role: automatic_mapping.get(role)
        for role in SUPPORTED_ROLES
    }

    # Manual corrections override automatic assignments.
    for role, position in manual_corrections.items():

        if position is not None:
            if (
                not isinstance(position, int)
                or isinstance(position, bool)
            ):
                raise ValueError(
                    f"Invalid column position for role '{role}'."
                )

            if position not in valid_positions:
                raise ValueError(
                    f"Column position {position} does not exist."
                )

        mapping[role] = position

    # Ensure that one column is not assigned to multiple roles.
    assigned_positions = {}

    for role, position in mapping.items():
        if position is None:
            continue

        if position in assigned_positions:
            previous_role = assigned_positions[position]

            raise ValueError(
                f"Column position {position} is assigned to both "
                f"'{previous_role}' and '{role}'."
            )

        assigned_positions[position] = role

    if mapping["review_text"] is None:
        raise ValueError(
            "A review_text column must be assigned."
        )

    return mapping


def build_mapping_details(
    detections: list[dict],
    mapping: dict,
) -> dict:
    """
    Build mapping metadata for review and manual correction.
    """

    columns = []

    position_to_role = {
        position: role
        for role, position in mapping.items()
        if position is not None
    }

    for detection in detections:
        position = detection["column_position"]

        columns.append(
            {
                "column_position": position,
                "original_name": detection["original_name"],
                "normalized_name": detection["normalized_name"],
                "suggested_role": detection["suggested_role"],
                "assigned_role": position_to_role.get(position),
                "confidence": detection["confidence"],
                "confidence_level": detection["confidence_level"],
                "detection_method": detection["detection_method"],
                "has_conflict": detection["has_conflict"],
                "reason": detection["reason"],
            }
        )

    return {
        "mapping": mapping,
        "columns": columns,
        "available_roles": [
            role
            for role, position in mapping.items()
            if position is not None
        ],
        "unmapped_roles": [
            role
            for role, position in mapping.items()
            if position is None
        ],
    }