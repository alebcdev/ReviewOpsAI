from collections import Counter
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from services.api_client import get_dataset_summary, list_datasets


OPTIONAL_FIELD_LABELS = {
    "rating": "Rating",
    "product": "Product",
    "review_date": "Review date",
    "user_id": "User ID",
    "country": "Country",
    "source": "Source",
}


def _format_created_at(value: str) -> str:
    created_at = datetime.fromisoformat(value.replace("Z", "+00:00"))

    if created_at.tzinfo is None:
        return created_at.strftime("%b %d, %Y · %H:%M")

    return created_at.astimezone(timezone.utc).strftime(
        "%b %d, %Y · %H:%M UTC"
    )


def _format_count(value: int) -> str:
    return f"{value:,}"


def _format_rating(value: float | None) -> str:
    return f"{value:.2f}" if value is not None else "N/A"


def _render_navigation_links() -> None:
    with st.container(horizontal=True):
        st.page_link(
            "app_pages/dashboard.py",
            label="Go to dashboard",
            icon=":material/dashboard:",
        )
        st.page_link(
            "app_pages/import_reviews.py",
            label="Import reviews",
            icon=":material/upload_file:",
        )


def _render_no_datasets(*, completed_only: bool) -> None:
    if completed_only:
        st.info(
            "Import and confirm a review dataset to view its analytics.",
            title="No completed datasets",
        )
    else:
        st.info(
            "Import a review dataset to view its analytics.",
            title="No datasets available",
        )
    _render_navigation_links()


def _render_dataset_selector() -> str | None:
    try:
        with st.spinner("Loading available datasets..."):
            datasets = list_datasets()["datasets"]
    except RuntimeError as error:
        st.error(
            f"Could not load the dataset list: {error}",
            title="Dataset list unavailable",
        )
        st.caption("Your active dataset selection has been kept.")
        if st.button(
            "Retry",
            key="retry_dataset_analytics_list",
            icon=":material/refresh:",
        ):
            st.rerun()
        return None

    if not datasets:
        _render_no_datasets(completed_only=False)
        return None

    completed_datasets = [
        dataset
        for dataset in datasets
        if dataset["status"] == "completed"
    ]
    if not completed_datasets:
        _render_no_datasets(completed_only=True)
        return None

    completed_ids = [
        dataset["dataset_id"]
        for dataset in completed_datasets
    ]
    active_dataset_id = st.session_state.get("active_dataset_id")

    filename_counts = Counter(
        dataset["filename"] for dataset in completed_datasets
    )
    selection_labels = {}
    for dataset in completed_datasets:
        dataset_id = dataset["dataset_id"]
        label = (
            f"{dataset['filename']} · "
            f"{_format_created_at(dataset['created_at'])}"
        )
        if filename_counts[dataset["filename"]] > 1:
            label += f" · …{dataset_id[-8:]}"
        selection_labels[dataset_id] = label

    if (
        active_dataset_id is not None
        and active_dataset_id not in completed_ids
    ):
        st.warning(
            "The active dataset is no longer available. Select a completed "
            "dataset to update the shared selection.",
            title="Active dataset unavailable",
        )
        selected_dataset_id = st.selectbox(
            "Dataset",
            options=completed_ids,
            format_func=selection_labels.__getitem__,
            index=None,
        )
        if selected_dataset_id is not None:
            st.session_state["active_dataset_id"] = selected_dataset_id
        return selected_dataset_id

    active_index = (
        completed_ids.index(active_dataset_id)
        if active_dataset_id in completed_ids
        else None
    )
    selected_dataset_id = st.selectbox(
        "Dataset",
        options=completed_ids,
        format_func=selection_labels.__getitem__,
        key="active_dataset_id",
        persist_state="session",
        index=active_index,
    )
    if selected_dataset_id is None:
        st.info("Select a completed dataset to view its analytics.")
    return selected_dataset_id


def _render_summary_error(error: RuntimeError) -> None:
    message = str(error)

    if "API returned HTTP 404:" in message:
        st.error(
            "The selected dataset could not be found. It may have been removed.",
            title="Dataset not found",
        )
        _render_navigation_links()
        return

    if "API returned HTTP 409:" in message:
        st.warning(
            "The selected dataset is not currently available for analysis.",
            title="Dataset unavailable",
        )
        _render_navigation_links()
        return

    st.error(
        "Could not load analytics for the selected dataset. Please try again.",
        title="Dataset analytics unavailable",
    )
    st.caption("Your active dataset selection has been kept.")
    if st.button(
        "Retry",
        key="retry_dataset_analytics",
        icon=":material/refresh:",
    ):
        st.rerun()


def _render_rating_analytics(summary: dict) -> None:
    ratings = summary["ratings"]
    available_fields = summary["available_fields"]

    st.subheader("Rating analytics")
    with st.grid(2, gap="small"):
        st.metric(
            "Average rating",
            _format_rating(ratings["average_rating"]),
            border=True,
        )
        st.metric(
            "Reviews with rating",
            _format_count(ratings["rated_review_count"]),
            border=True,
        )

    if not ratings["available"]:
        st.info("No ratings available for this dataset.")
        if available_fields["rating"]:
            st.caption(
                "The rating field is mapped, but there are no usable values "
                "for rating statistics."
            )
        else:
            st.caption("This dataset has no mapped rating field.")
        return

    distribution = ratings["distribution"]
    if not distribution:
        st.info("No rating distribution is available for this dataset.")
        return

    rating_data = pd.DataFrame(distribution)
    st.bar_chart(
        rating_data,
        x="rating",
        y="review_count",
        alt="Review counts for each exact rating value in this import",
    )


def _render_available_fields(available_fields: dict) -> None:
    st.subheader("Available fields")
    st.caption(
        "Availability reflects the column mapping. It does not guarantee "
        "that every row contains a value."
    )

    with st.grid(3, gap="small"):
        for role, label in OPTIONAL_FIELD_LABELS.items():
            with st.container(border=True):
                st.markdown(f"**{label}**")
                available = available_fields[role]
                st.badge(
                    "Available" if available else "Unavailable",
                    color="green" if available else "gray",
                )


def _render_duplicate_information(summary: dict) -> None:
    st.subheader("Duplicate content")
    content_group = summary["content_group"]

    if content_group is None:
        st.info("No other import with matching content was detected.")
        return

    canonical_dataset_id = content_group["canonical_dataset_id"]
    st.caption(f"Canonical dataset ID: {canonical_dataset_id}")
    st.metric(
        "Imports with matching content",
        _format_count(content_group["import_count"]),
        border=True,
    )
    if content_group["match_type"] == "sha256":
        st.caption("Match type: Exact SHA-256 content")
    else:
        st.caption(f"Match type: {content_group['match_type']}")

    if content_group["mapping_variants"]:
        st.warning(
            "This content group has different column mappings. "
            "The metrics above still describe this import only.",
            title="Mapping variations detected",
        )


def _render_dataset_summary(summary: dict) -> None:
    st.subheader(summary["filename"])
    status = summary["status"]
    st.badge(
        status.title(),
        color="green" if status == "completed" else "gray",
    )
    st.caption(
        f"Imported {_format_created_at(summary['created_at'])} · "
        f"Import …{summary['dataset_id'][-8:]}"
    )
    st.caption(
        "Metrics below describe this import only. Invalid records are counted "
        "but are not stored as review records."
    )

    records = summary["records"]
    with st.grid(4, gap="small"):
        st.metric("Total records", _format_count(records["total"]), border=True)
        st.metric("Valid records", _format_count(records["valid"]), border=True)
        st.metric(
            "Invalid records",
            _format_count(records["invalid"]),
            border=True,
        )
        st.metric(
            "Data quality",
            f"{records['valid_percent']:.1f}%",
            border=True,
        )

    ratings_column, fields_column = st.columns(2)
    with ratings_column:
        with st.container(border=True):
            _render_rating_analytics(summary)

    with fields_column:
        with st.container(border=True):
            _render_available_fields(summary["available_fields"])

    with st.container(border=True):
        _render_duplicate_information(summary)


selected_dataset_id = _render_dataset_selector()

if selected_dataset_id is not None:
    try:
        with st.spinner("Loading dataset analytics..."):
            dataset_summary = get_dataset_summary(selected_dataset_id)
    except RuntimeError as error:
        _render_summary_error(error)
    else:
        _render_dataset_summary(dataset_summary)
