from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from services.api_client import (
    get_dataset_overview,
    get_dataset_summary,
    list_datasets,
)


DATASET_SELECTOR_KEY = "dashboard_dataset_selector"
VIEW_OPTIONS = ("Global overview", "Dataset overview")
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


def _update_active_dataset() -> None:
    st.session_state["active_dataset_id"] = st.session_state[
        DATASET_SELECTOR_KEY
    ]


def _render_import_link() -> None:
    st.page_link(
        "app_pages/import_reviews.py",
        label="Import reviews",
        icon=":material/upload_file:",
    )


def _render_page_links() -> None:
    with st.container(horizontal=True):
        st.page_link(
            "app_pages/dataset_analytics.py",
            label="Dataset Analytics (placeholder)",
            icon=":material/analytics:",
        )
        st.page_link(
            "app_pages/assistant.py",
            label="AI Assistant",
            icon=":material/chat:",
        )
        st.page_link(
            "app_pages/import_reviews.py",
            label="Import reviews",
            icon=":material/upload_file:",
        )


def _render_metric_grid(
    metrics: list[tuple[str, str]],
    *,
    columns: int = 3,
) -> None:
    with st.grid(columns, gap="small"):
        for label, value in metrics:
            st.metric(label, value, border=True)


def _render_global_ratings(ratings: dict) -> None:
    st.subheader("Rating distribution")
    distribution = ratings["distribution"]

    if not ratings["available"] or not distribution:
        st.info("No rating distribution is available yet.")
        return

    rating_data = pd.DataFrame(distribution)
    st.bar_chart(
        rating_data,
        x="rating",
        y="review_count",
        alt="Review counts for each exact rating value",
    )


def _render_import_activity(imports_over_time: list[dict]) -> None:
    st.subheader("Import activity")

    if not imports_over_time:
        st.info("No import activity is available yet.")
        return

    activity = pd.DataFrame(imports_over_time)
    activity["period"] = pd.to_datetime(activity["period"])
    st.line_chart(
        activity,
        x="period",
        y=["import_count", "unique_content_count"],
        alt="Daily imports compared with first imports of unique content",
    )


def _render_recent_imports(overview: dict) -> None:
    st.subheader("Recent imports")
    recent_imports = overview["recent_imports"]

    if not recent_imports:
        if overview["imports"]["import_count"] == 0:
            st.info(
                "Import customer reviews to see your data overview.",
                title="No imports yet",
            )
            _render_import_link()
        else:
            st.info("No recent imports are available.")
        return

    rows = []
    for dataset in recent_imports:
        content_group = dataset["content_group"]
        rows.append(
            {
                "Filename": dataset["filename"],
                "Created": _format_created_at(dataset["created_at"]),
                "Records": dataset["row_count"],
                "Valid records": dataset["valid_row_count"],
                "Status": dataset["status"].title(),
                "Duplicate": (
                    f"Yes · {content_group['import_count']} imports"
                    if content_group is not None
                    else "No"
                ),
                "Mapping": (
                    "Review variants"
                    if content_group is not None
                    and content_group["mapping_variants"]
                    else "—"
                ),
            }
        )

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        alt="Latest completed imports and duplicate-content metadata",
    )


def _render_global_overview() -> None:
    try:
        with st.spinner("Loading global overview..."):
            overview = get_dataset_overview()
    except RuntimeError as error:
        st.error(
            f"Could not load the global overview: {error}",
            title="Overview unavailable",
        )
        if st.button(
            "Retry",
            key="retry_dataset_overview",
            icon=":material/refresh:",
        ):
            st.rerun()
        return

    imports = overview["imports"]
    records = overview["records"]
    ratings = overview["ratings"]

    _render_metric_grid(
        [
            ("Total records", _format_count(records["total"])),
            (
                "Average rating",
                _format_rating(ratings["average_rating"])
                if ratings["available"]
                else "N/A",
            ),
            (
                "Unique contents",
                _format_count(imports["unique_content_count"]),
            ),
            ("Data quality", f"{records['valid_percent']:.1f}%"),
            ("Total imports", _format_count(imports["import_count"])),
            (
                "Duplicate imports",
                _format_count(imports["duplicate_import_count"]),
            ),
        ]
    )
    st.caption(
        "Record and rating statistics use one representative per exact CSV "
        "content hash; import totals include completed imports only."
    )
    if not ratings["available"]:
        st.info("No ratings are available in the imported content.")

    activity_column, ratings_column = st.columns(2)
    with activity_column:
        with st.container(border=True):
            _render_import_activity(overview["imports_over_time"])

    with ratings_column:
        with st.container(border=True):
            _render_global_ratings(ratings)

    with st.container(border=True):
        _render_recent_imports(overview)


def _render_dataset_fields(available_fields: dict) -> None:
    st.subheader("Available fields")
    st.caption(
        "Availability reflects the column mapping; it does not guarantee "
        "that every row has a non-null value."
    )
    columns = st.columns(3)

    for index, (role, label) in enumerate(OPTIONAL_FIELD_LABELS.items()):
        with columns[index % len(columns)]:
            with st.container(border=True):
                st.markdown(f"**{label}**")
                available = available_fields[role]
                st.badge(
                    "Available" if available else "Unavailable",
                    color="green" if available else "gray",
                )


def _render_dataset_ratings(summary: dict) -> None:
    ratings = summary["ratings"]
    available_fields = summary["available_fields"]
    st.subheader("Ratings")

    if not ratings["available"]:
        st.info(
            "No ratings available for this dataset",
            title="Rating statistics unavailable",
        )
        if available_fields["rating"]:
            st.caption(
                "The rating field is mapped, but there are no usable values "
                "for these statistics."
            )
        else:
            st.caption("This dataset has no mapped rating field.")
        return

    with st.grid(2, gap="small"):
        st.metric(
            "Average rating",
            _format_rating(ratings["average_rating"]),
            border=True,
        )
        st.metric(
            "Rated reviews",
            _format_count(ratings["rated_review_count"]),
            border=True,
        )

    if not ratings["distribution"]:
        st.info("No rating distribution is available for this dataset.")
        return

    rating_data = pd.DataFrame(ratings["distribution"])
    st.bar_chart(
        rating_data,
        x="rating",
        y="review_count",
        alt="Review counts for each exact dataset rating value",
    )


def _render_duplicate_information(summary: dict) -> None:
    content_group = summary["content_group"]
    st.subheader("Duplicate imports")

    if content_group is None:
        st.info("No other completed import with the same content was detected.")
        return

    with st.container(border=True):
        canonical_id = content_group["canonical_dataset_id"]
        st.caption(f"Canonical dataset: …{canonical_id[-8:]}")
        st.metric(
            "Imports with matching content",
            _format_count(content_group["import_count"]),
        )
        st.caption("Match type: Exact SHA-256 content")

        if summary["mapping_variants"]:
            st.warning(
                "This content group has different column mappings.",
                title="Mapping variations detected",
            )


def _render_dataset_summary(summary: dict) -> None:
    st.subheader(summary["filename"])
    st.caption(
        f"Created {_format_created_at(summary['created_at'])} · "
        f"Import …{summary['dataset_id'][-8:]}"
    )

    records = summary["records"]
    _render_metric_grid(
        [
            ("Total records", _format_count(records["total"])),
            ("Valid records", _format_count(records["valid"])),
            ("Invalid records", _format_count(records["invalid"])),
            ("Data quality", f"{records['valid_percent']:.1f}%"),
        ],
        columns=4,
    )

    ratings_column, fields_column = st.columns(2)
    with ratings_column:
        with st.container(border=True):
            _render_dataset_ratings(summary)

    with fields_column:
        with st.container(border=True):
            _render_dataset_fields(summary["available_fields"])
            _render_duplicate_information(summary)


def _render_dataset_overview() -> None:
    try:
        with st.spinner("Loading datasets..."):
            datasets = list_datasets()["datasets"]
    except RuntimeError as error:
        st.error(
            f"Could not load the dataset list: {error}",
            title="Dataset list unavailable",
        )
        if st.button(
            "Retry",
            key="retry_dataset_list",
            icon=":material/refresh:",
        ):
            st.rerun()
        return

    if not datasets:
        st.session_state["active_dataset_id"] = None
        st.session_state[DATASET_SELECTOR_KEY] = None
        st.info(
            "Import customer reviews to select a dataset and view its metrics.",
            title="No datasets yet",
        )
        _render_import_link()
        return

    completed_datasets = [
        dataset
        for dataset in datasets
        if dataset["status"] == "completed"
    ]
    completed_ids = [
        dataset["dataset_id"]
        for dataset in completed_datasets
    ]

    if not completed_datasets:
        st.session_state["active_dataset_id"] = None
        st.session_state[DATASET_SELECTOR_KEY] = None
        st.info(
            "Import and confirm a dataset before viewing its metrics.",
            title="No completed datasets",
        )
        _render_import_link()
        return

    active_dataset_id = st.session_state.get("active_dataset_id")
    if active_dataset_id not in completed_ids:
        active_dataset_id = completed_ids[0]
        st.session_state["active_dataset_id"] = active_dataset_id

    st.session_state[DATASET_SELECTOR_KEY] = active_dataset_id
    selection_labels = {
        dataset["dataset_id"]: (
            f"{dataset['filename']} · "
            f"{_format_created_at(dataset['created_at'])} · "
            f"…{dataset['dataset_id'][-8:]}"
        )
        for dataset in completed_datasets
    }
    selected_dataset_id = st.selectbox(
        "Dataset",
        options=completed_ids,
        format_func=selection_labels.__getitem__,
        key=DATASET_SELECTOR_KEY,
        persist_state="session",
        on_change=_update_active_dataset,
    )
    st.session_state["active_dataset_id"] = selected_dataset_id

    try:
        with st.spinner("Loading dataset overview..."):
            summary = get_dataset_summary(selected_dataset_id)
    except RuntimeError as error:
        st.error(
            f"Could not load the selected dataset: {error}",
            title="Dataset overview unavailable",
        )
        if st.button(
            "Retry",
            key="retry_dataset_summary",
            icon=":material/refresh:",
        ):
            st.rerun()
        return

    _render_dataset_summary(summary)


st.caption("A clear view of your review data and import activity.")
active_view = st.segmented_control(
    "Dashboard view",
    options=VIEW_OPTIONS,
    default=VIEW_OPTIONS[0],
    key="dashboard_view",
)

if active_view == "Dataset overview":
    _render_dataset_overview()
else:
    _render_global_overview()

_render_page_links()
