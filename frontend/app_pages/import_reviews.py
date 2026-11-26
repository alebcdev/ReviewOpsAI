import pandas as pd
import streamlit as st

from services.api_client import (
    check_api_health,
    confirm_ingestion,
    upload_csv,
)


SUPPORTED_ROLES = {
    "review_text": "Review text",
    "rating": "Rating",
    "product": "Product",
    "review_date": "Review date",
    "user_id": "User ID",
    "country": "Country",
    "source": "Source",
}
REQUIRED_ROLES = {"review_text"}
MAX_UPLOAD_SIZE = 25 * 1024 * 1024


def _remember_uploaded_file() -> None:
    uploaded_file = st.session_state.get("csv_upload")

    if uploaded_file is not None:
        st.session_state["pending_csv"] = {
            "filename": uploaded_file.name,
            "content": uploaded_file.getvalue(),
            "size": uploaded_file.size,
        }


def _column_label(position: int, names_by_position: dict[int, str]) -> str:
    name = names_by_position.get(position, "")
    return f"Column {position + 1} · {name}" if name else f"Column {position + 1}"


api_available, api_message = check_api_health()

st.markdown(
    "Upload a CSV of customer reviews. We’ll inspect its structure "
    "and suggest the fields to import."
)
st.caption("CSV files only · Maximum size: 25 MB")

if api_available:
    st.badge("Import service ready", icon=":material/check_circle:", color="green")
else:
    st.error(api_message)

uploaded_file = st.file_uploader(
    "Choose a CSV file",
    type=["csv"],
    key="csv_upload",
    on_change=_remember_uploaded_file,
    help="Maximum file size: 25 MB.",
)

pending_csv = st.session_state.get("pending_csv")

if pending_csv is not None:
    st.caption(
        f"Selected file: {pending_csv['filename']} "
        f"({pending_csv['size'] / (1024 * 1024):.2f} MB)"
    )

    if pending_csv["size"] > MAX_UPLOAD_SIZE:
        st.error("This file exceeds the 25 MB limit.")
    elif st.button(
        "Inspect CSV",
        type="primary",
        disabled=not api_available,
        key="inspect_csv",
        icon=":material/search:",
    ):
        try:
            with st.spinner("Inspecting your CSV..."):
                result = upload_csv(
                    pending_csv["filename"],
                    pending_csv["content"],
                )

            st.session_state["ingestion_result"] = result
            st.session_state["pending_csv"] = None

        except RuntimeError as error:
            st.error(f"Could not inspect this file: {error}")


result = st.session_state.get("ingestion_result")

if result is not None:
    ingestion_id = result["ingestion_id"]
    metadata = result["metadata"]
    mapping_details = result["mapping_details"]
    automatic_mapping = mapping_details["mapping"]
    detected_columns = mapping_details["columns"]
    column_positions = [
        column["column_position"]
        for column in detected_columns
    ]
    names_by_position = {
        column["column_position"]: column["original_name"]
        for column in detected_columns
    }

    candidates_by_role = {
        role: []
        for role in SUPPORTED_ROLES
    }

    for column in detected_columns:
        role = column.get("suggested_role")
        if role in candidates_by_role:
            candidates_by_role[role].append(column)

    conflicted_roles = {
        role
        for role, candidates in candidates_by_role.items()
        if len(candidates) > 1
        or any(candidate.get("has_conflict") for candidate in candidates)
    }
    low_confidence_roles = {
        role
        for role, candidates in candidates_by_role.items()
        if any(
            candidate.get("confidence_level") == "low_confidence"
            for candidate in candidates
        )
    }
    roles_to_review = (
        conflicted_roles
        | low_confidence_roles
    )

    if automatic_mapping.get("review_text") is None:
        roles_to_review.add("review_text")

    selected_mapping = {}
    for role in SUPPORTED_ROLES:
        state_key = f"mapping_{ingestion_id}_{role}"
        selection = st.session_state.get(
            state_key,
            automatic_mapping.get(role),
        )
        if selection is not None and selection not in column_positions:
            selection = automatic_mapping.get(role)
        selected_mapping[role] = selection

    st.subheader("Inspection results")

    summary_columns = st.columns(2)
    summary_columns[0].metric(
        "Rows found",
        metadata.get("row_count", 0),
    )
    summary_columns[1].metric(
        "Columns found",
        metadata.get("column_count", len(detected_columns)),
    )

    csv_warnings = metadata.get("warnings") or []
    for warning in csv_warnings:
        st.warning(warning)

    st.subheader("Fields identified")

    with st.container(border=True):
        assigned_rows = []
        for role, label in SUPPORTED_ROLES.items():
            position = selected_mapping[role]
            if position is None:
                continue

            backend_detection = next(
                (
                    column
                    for column in candidates_by_role[role]
                    if column["column_position"] == position
                ),
                None,
            )

            if position != automatic_mapping.get(role):
                detection_status = "Manual selection"
            elif backend_detection is not None:
                level = backend_detection.get("confidence_level")
                if level == "high_confidence":
                    detection_status = "High confidence"
                elif level == "low_confidence":
                    detection_status = "Needs review"
                else:
                    detection_status = "Detected"
            else:
                detection_status = "Manual selection"

            assigned_rows.append(
                {
                    "Field": (
                        f"{label} (required)"
                        if role in REQUIRED_ROLES
                        else label
                    ),
                    "CSV column": _column_label(
                        position,
                        names_by_position,
                    ),
                    "Status": detection_status,
                }
            )

        if assigned_rows:
            st.dataframe(
                pd.DataFrame(assigned_rows),
                hide_index=True,
                width="stretch",
                alt="Fields identified in the CSV",
            )
        else:
            st.info("No review fields were identified automatically.")

        absent_optional_roles = [
            SUPPORTED_ROLES[role]
            for role in SUPPORTED_ROLES
            if role not in REQUIRED_ROLES
            and not candidates_by_role[role]
            and selected_mapping[role] is None
        ]
        if absent_optional_roles:
            st.caption(
                "Optional fields not found: "
                + ", ".join(absent_optional_roles)
                + "."
            )

    for role in SUPPORTED_ROLES:
        candidates = candidates_by_role[role]
        if role in conflicted_roles:
            candidate_names = ", ".join(
                _column_label(
                    column["column_position"],
                    names_by_position,
                )
                for column in candidates
            )
            st.warning(
                f"More than one column may contain "
                f"{SUPPORTED_ROLES[role].lower()}: {candidate_names}. "
                "Choose the correct column below."
            )
        elif role in low_confidence_roles:
            detection = candidates[0]
            confidence = detection.get("confidence")
            confidence_text = (
                f" ({confidence:.0%})"
                if isinstance(confidence, (int, float))
                and not isinstance(confidence, bool)
                else ""
            )
            reason = detection.get("reason")
            message = (
                f"The suggested {SUPPORTED_ROLES[role].lower()} "
                f"has low confidence{confidence_text}. "
                "You can accept it or choose another column."
            )
            if reason:
                message = f"{message} {reason}"
            st.warning(message)
        elif role == "review_text" and selected_mapping[role] is None:
            st.warning(
                "A review text column is required before this dataset "
                "can be imported."
            )

    review_all_fields = st.toggle(
        "Review all fields manually",
        key=f"review_all_mappings_{ingestion_id}",
        persist_state="session",
    )

    editable_roles = (
        list(SUPPORTED_ROLES)
        if review_all_fields
        else [
            role
            for role in SUPPORTED_ROLES
            if role in roles_to_review
        ]
    )

    if editable_roles:
        st.subheader(
            "Adjust field assignments"
            if review_all_fields
            else "Resolve the fields that need review"
        )

        for role in editable_roles:
            selected_position = selected_mapping[role]
            positions_used_elsewhere = {
                position
                for other_role, position in selected_mapping.items()
                if other_role != role and position is not None
            }
            options = [None] + [
                position
                for position in column_positions
                if position not in positions_used_elsewhere
                or position == selected_position
            ]
            if selected_position not in options:
                options.append(selected_position)

            selected_mapping[role] = st.selectbox(
                (
                    f"{SUPPORTED_ROLES[role]} "
                    f"{'(required)' if role in REQUIRED_ROLES else ''}"
                ).strip(),
                options=options,
                index=options.index(selected_position),
                format_func=lambda position: (
                    "Not assigned"
                    if position is None
                    else _column_label(position, names_by_position)
                ),
                key=f"mapping_{ingestion_id}_{role}",
                persist_state="session",
            )

    assigned_positions = [
        position
        for position in selected_mapping.values()
        if position is not None
    ]
    has_duplicates = len(assigned_positions) != len(
        set(assigned_positions)
    )
    missing_review_text = selected_mapping["review_text"] is None

    if has_duplicates:
        st.error(
            "A CSV column can only be assigned to one field. "
            "Choose a different column for each assignment."
        )

    st.subheader("Preview")
    preview = result["preview"]
    preview_names = [
        column["name"]
        for column in preview["columns"]
    ]
    duplicate_names = {
        name
        for name in preview_names
        if preview_names.count(name) > 1
    }
    display_names = [
        (
            f"{column['name']} (column {column['position'] + 1})"
            if column["name"] in duplicate_names
            else column["name"]
        )
        for column in preview["columns"]
    ]
    st.dataframe(
        pd.DataFrame(
            preview["rows"],
            columns=display_names,
        ),
        hide_index=True,
        width="stretch",
        alt="Preview of the first rows in the CSV",
    )

    st.subheader("Ready to import")
    st.caption(
        f"{metadata.get('row_count', 0)} rows were found. "
        "The backend validates rows during import."
    )

    final_mapping_rows = [
        {
            "Field": (
                f"{label} (required)"
                if role in REQUIRED_ROLES
                else label
            ),
            "CSV column": (
                _column_label(selected_mapping[role], names_by_position)
                if selected_mapping[role] is not None
                else "Not assigned"
            ),
        }
        for role, label in SUPPORTED_ROLES.items()
    ]
    st.dataframe(
        pd.DataFrame(final_mapping_rows),
        hide_index=True,
        width="stretch",
        alt="Field assignments that will be used for import",
    )

    confirmations = st.session_state["ingestion_confirmation"]
    if ingestion_id not in confirmations:
        if st.button(
            "Confirm import",
            type="primary",
            disabled=(
                not api_available
                or has_duplicates
                or missing_review_text
            ),
            key="confirm_ingestion",
            icon=":material/check:",
        ):
            manual_corrections = {
                role: position
                for role, position in selected_mapping.items()
                if position != automatic_mapping.get(role)
            }

            try:
                with st.spinner("Validating and saving reviews..."):
                    confirmation = confirm_ingestion(
                        ingestion_id,
                        manual_corrections,
                    )

                confirmations[ingestion_id] = confirmation
                st.session_state["active_dataset_id"] = (
                    confirmation["dataset_id"]
                )
                st.rerun()

            except RuntimeError as error:
                st.error(f"Import could not be confirmed: {error}")

    confirmation = confirmations.get(ingestion_id)
    if confirmation:
        st.subheader("Import complete")
        st.success("The dataset was imported successfully.")
        st.write(f"**Dataset ID:** `{confirmation['dataset_id']}`")

        result_columns = st.columns(3)
        result_columns[0].metric("Rows processed", confirmation["row_count"])
        result_columns[1].metric(
            "Valid rows",
            confirmation["valid_row_count"],
        )
        result_columns[2].metric(
            "Invalid rows",
            confirmation["invalid_row_count"],
        )

        warning_count = confirmation.get("summary", {}).get(
            "records_with_warnings"
        )
        if warning_count:
            st.warning(
                f"{warning_count} rows contain validation warnings."
            )

        with st.container(horizontal=True):
            st.page_link(
                "app_pages/dataset_analytics.py",
                label="Open dataset analytics",
                icon=":material/analytics:",
            )
            st.page_link(
                "app_pages/assistant.py",
                label="Ask the AI assistant",
                icon=":material/chat:",
            )
