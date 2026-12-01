import sys
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"

if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))


def _dataset(
    dataset_id: str,
    filename: str,
    created_at: str,
    *,
    status: str = "completed",
    row_count: int = 10,
    valid_row_count: int = 8,
    invalid_row_count: int = 2,
    content_group: dict | None = None,
):
    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "created_at": created_at,
        "row_count": row_count,
        "valid_row_count": valid_row_count,
        "invalid_row_count": invalid_row_count,
        "status": status,
        "content_group": content_group,
    }


def _overview(
    *,
    import_count: int = 3,
    recent_imports: list | None = None,
    ratings: dict | None = None,
    imports_over_time: list | None = None,
):
    has_imports = import_count > 0
    return {
        "imports": {
            "import_count": import_count,
            "unique_content_count": 2 if has_imports else 0,
            "duplicate_import_count": 1 if has_imports else 0,
            "mapping_variant_group_count": 1 if has_imports else 0,
        },
        "records": {
            "total": 18 if has_imports else 0,
            "valid": 16 if has_imports else 0,
            "invalid": 2 if has_imports else 0,
            "valid_percent": 88.8888888889 if has_imports else 0.0,
        },
        "ratings": ratings if ratings is not None else {
            "available": True,
            "rated_review_count": 2,
            "average_rating": 4.625,
            "distribution": [
                {"rating": 4.25, "review_count": 1},
                {"rating": 5.0, "review_count": 1},
            ],
        },
        "imports_over_time": (
            imports_over_time
            if imports_over_time is not None
            else [
            {
                "period": "2026-11-30",
                "import_count": 2,
                "unique_content_count": 1,
            },
            {
                "period": "2026-12-01",
                "import_count": 1,
                "unique_content_count": 1,
            },
            ]
        ),
        "recent_imports": recent_imports
        if recent_imports is not None
        else [
            _dataset(
                str(UUID(int=1)),
                "duplicate.csv",
                "2026-12-01T10:00:00Z",
                row_count=12,
                valid_row_count=10,
                invalid_row_count=2,
                content_group={
                    "canonical_dataset_id": str(UUID(int=1)),
                    "import_count": 2,
                    "match_type": "sha256",
                    "mapping_variants": True,
                },
            ),
            _dataset(
                str(UUID(int=2)),
                "unique.csv",
                "2026-11-30T10:00:00Z",
                content_group=None,
            ),
        ],
    }


def _summary(
    dataset_id: str,
    filename: str = "reviews.csv",
    *,
    rating_mapped: bool = True,
    ratings: dict | None = None,
    content_group: dict | None = None,
    mapping_variants: bool = False,
):
    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "created_at": "2026-12-01T10:00:00Z",
        "status": "completed",
        "records": {
            "total": 12,
            "valid": 10,
            "invalid": 2,
            "valid_percent": 83.3333333333,
        },
        "ratings": ratings if ratings is not None else {
            "available": True,
            "rated_review_count": 2,
            "average_rating": 4.625,
            "distribution": [
                {"rating": 4.25, "review_count": 1},
                {"rating": 5.0, "review_count": 1},
            ],
        },
        "available_fields": {
            "rating": rating_mapped,
            "product": True,
            "review_date": False,
            "user_id": False,
            "country": True,
            "source": False,
        },
        "content_group": content_group,
        "mapping_variants": mapping_variants,
    }


def _new_app(active_dataset_id: str | None = None) -> AppTest:
    app = AppTest.from_file(
        str(FRONTEND / "app.py"),
        default_timeout=15,
    )
    if active_dataset_id is not None:
        app.session_state["active_dataset_id"] = active_dataset_id
    return app


def _select_dataset_view(app: AppTest) -> AppTest:
    return app.segmented_control(key="dashboard_view").set_value(
        "Dataset overview"
    ).run()


def _metrics_by_label(app: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in app.metric}


def test_global_overview_is_default_and_uses_only_overview_data():
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ) as overview_mock,
        patch("services.api_client.list_datasets") as list_mock,
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _new_app().run()

    assert not app.exception
    assert app.segmented_control(key="dashboard_view").value == (
        "Global overview"
    )
    overview_mock.assert_called_once_with()
    list_mock.assert_not_called()
    summary_mock.assert_not_called()


def test_global_overview_shows_six_kpis_and_exact_rating_data():
    overview = _overview()
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=overview,
        ),
        patch("services.api_client.list_datasets") as list_mock,
        patch("services.api_client.get_dataset_summary") as summary_mock,
        patch("streamlit.bar_chart") as bar_chart_mock,
    ):
        app = _new_app().run()

    metrics = _metrics_by_label(app)
    assert metrics == {
        "Total records": "18",
        "Average rating": "4.62",
        "Unique contents": "2",
        "Data quality": "88.9%",
        "Total imports": "3",
        "Duplicate imports": "1",
    }
    assert list_mock.call_count == 0
    assert summary_mock.call_count == 0
    ratings_frame = bar_chart_mock.call_args.args[0]
    assert ratings_frame["rating"].tolist() == [4.25, 5.0]
    assert ratings_frame["review_count"].tolist() == [1, 1]


def test_import_activity_uses_each_period_and_both_import_counts():
    overview = _overview()
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=overview,
        ),
        patch("services.api_client.list_datasets"),
        patch("services.api_client.get_dataset_summary"),
        patch("streamlit.line_chart") as line_chart_mock,
    ):
        app = _new_app().run()

    assert not app.exception
    activity_frame = line_chart_mock.call_args.args[0]
    assert activity_frame["period"].dt.strftime("%Y-%m-%d").tolist() == [
        "2026-11-30",
        "2026-12-01",
    ]
    assert activity_frame["import_count"].tolist() == [2, 1]
    assert activity_frame["unique_content_count"].tolist() == [1, 1]


def test_recent_imports_show_duplicate_and_mapping_metadata():
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch("services.api_client.list_datasets"),
        patch("services.api_client.get_dataset_summary"),
    ):
        app = _new_app().run()

    tables = app.get("dataframe")
    assert len(tables) == 1
    rendered_table = str(tables[0].proto)
    assert "duplicate.csv" in rendered_table
    assert "Yes" in rendered_table
    assert "Review variants" in rendered_table
    assert str(UUID(int=1)) not in rendered_table


def test_empty_global_overview_has_import_call_to_action():
    overview = _overview(
        import_count=0,
        recent_imports=[],
        imports_over_time=[],
        ratings={
            "available": False,
            "rated_review_count": 0,
            "average_rating": None,
            "distribution": [],
        },
    )
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=overview,
        ),
        patch("services.api_client.list_datasets") as list_mock,
        patch("services.api_client.get_dataset_summary"),
    ):
        app = _new_app().run()

    assert not app.exception
    assert any(info.proto.title == "No imports yet" for info in app.info)
    assert any(
        link.value == "Import reviews"
        for link in app.page_link
    )
    assert any("No import activity" in info.value for info in app.info)
    assert any("No ratings" in info.value for info in app.info)
    list_mock.assert_not_called()


def test_dataset_overview_loads_summary_for_completed_selection_only():
    dataset_id = str(UUID(int=1))
    datasets = [
        _dataset(dataset_id, "reviews.csv", "2026-12-01T10:00:00Z"),
        _dataset(
            str(UUID(int=2)),
            "processing.csv",
            "2026-12-02T10:00:00Z",
            status="processing",
        ),
    ]
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ) as overview_mock,
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ) as list_mock,
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_summary(dataset_id),
        ) as summary_mock,
    ):
        app = _new_app().run()
        _select_dataset_view(app)

    assert not app.exception
    assert app.session_state["active_dataset_id"] == dataset_id
    options = app.selectbox(key="dashboard_dataset_selector").options
    assert len(options) == 1
    assert options[0].startswith("reviews.csv")
    assert options[0].endswith("00000001")
    overview_mock.assert_called_once_with()
    list_mock.assert_called_once_with()
    summary_mock.assert_called_once_with(dataset_id)
    assert any(
        "reviews.csv" in heading.value
        for heading in app.get("subheader")
    )


def test_dataset_selection_updates_shared_active_dataset_and_summary():
    first_id = str(UUID(int=1))
    second_id = str(UUID(int=2))
    datasets = [
        _dataset(first_id, "newest.csv", "2026-12-02T10:00:00Z"),
        _dataset(second_id, "older.csv", "2026-12-01T10:00:00Z"),
    ]
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ),
        patch(
            "services.api_client.get_dataset_summary",
            side_effect=[
                _summary(first_id, "newest.csv"),
                _summary(second_id, "older.csv"),
            ],
        ) as summary_mock,
    ):
        app = _new_app().run()
        _select_dataset_view(app)
        app.selectbox(key="dashboard_dataset_selector").select(second_id).run()

    assert not app.exception
    assert app.session_state["active_dataset_id"] == second_id
    assert app.selectbox(key="dashboard_dataset_selector").value == second_id
    summary_mock.assert_any_call(first_id)
    summary_mock.assert_any_call(second_id)


@pytest.mark.parametrize(
    ("rating_mapped", "expected_caption"),
    [
        (
            True,
            "The rating field is mapped, but there are no usable values "
            "for these statistics.",
        ),
        (False, "This dataset has no mapped rating field."),
    ],
)
def test_dataset_without_usable_ratings_explains_field_availability(
    rating_mapped,
    expected_caption,
):
    dataset_id = str(UUID(int=1))
    ratings = {
        "available": False,
        "rated_review_count": 0,
        "average_rating": None,
        "distribution": [],
    }
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    _dataset(
                        dataset_id,
                        "reviews.csv",
                        "2026-12-01T10:00:00Z",
                    )
                ]
            },
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_summary(
                dataset_id,
                rating_mapped=rating_mapped,
                ratings=ratings,
            ),
        ),
    ):
        app = _new_app().run()
        _select_dataset_view(app)

    assert not app.exception
    assert any(
        "No ratings available for this dataset" in info.value
        for info in app.info
    )
    assert any(expected_caption in caption.value for caption in app.caption)


def test_dataset_duplicate_group_and_mapping_warning_are_visible():
    dataset_id = str(UUID(int=1))
    group = {
        "canonical_dataset_id": str(UUID(int=1)),
        "import_count": 3,
        "match_type": "sha256",
        "mapping_variants": True,
    }
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    _dataset(
                        dataset_id,
                        "reviews.csv",
                        "2026-12-01T10:00:00Z",
                        content_group=group,
                    )
                ]
            },
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_summary(
                dataset_id,
                content_group=group,
                mapping_variants=True,
            ),
        ),
    ):
        app = _new_app().run()
        _select_dataset_view(app)

    assert not app.exception
    assert any(
        "Mapping variations detected" == warning.proto.title
        for warning in app.warning
    )
    assert any("Canonical dataset" in caption.value for caption in app.caption)
    assert any(
        "Exact SHA-256 content" in caption.value
        for caption in app.caption
    )
    assert any(
        metric.label == "Imports with matching content"
        and metric.value == "3"
        for metric in app.metric
    )


def test_dataset_without_duplicate_content_has_clear_state():
    dataset_id = str(UUID(int=1))
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    _dataset(
                        dataset_id,
                        "reviews.csv",
                        "2026-12-01T10:00:00Z",
                    )
                ]
            },
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_summary(dataset_id),
        ),
    ):
        app = _new_app().run()
        _select_dataset_view(app)

    assert not app.exception
    assert any(
        "No other completed import with the same content was detected."
        in info.value
        for info in app.info
    )


def test_dataset_view_handles_no_datasets_and_clears_active_selection():
    active_id = str(UUID(int=1))
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": []},
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _new_app(active_dataset_id=active_id).run()
        _select_dataset_view(app)

    assert not app.exception
    assert app.session_state["active_dataset_id"] is None
    assert any(info.proto.title == "No datasets yet" for info in app.info)
    assert any(link.value == "Import reviews" for link in app.page_link)
    summary_mock.assert_not_called()


def test_dataset_view_handles_no_completed_datasets():
    active_id = str(UUID(int=1))
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    _dataset(
                        active_id,
                        "processing.csv",
                        "2026-12-01T10:00:00Z",
                        status="processing",
                    )
                ]
            },
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _new_app(active_dataset_id=active_id).run()
        _select_dataset_view(app)

    assert not app.exception
    assert app.session_state["active_dataset_id"] is None
    assert any(
        info.proto.title == "No completed datasets"
        for info in app.info
    )
    summary_mock.assert_not_called()


def test_overview_error_is_not_an_empty_state_and_preserves_selection():
    active_id = str(UUID(int=1))
    with (
        patch(
            "services.api_client.get_dataset_overview",
            side_effect=RuntimeError("overview unavailable"),
        ),
        patch("services.api_client.list_datasets") as list_mock,
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _new_app(active_dataset_id=active_id).run()

    assert not app.exception
    assert any(
        error.proto.title == "Overview unavailable"
        for error in app.error
    )
    assert app.session_state["active_dataset_id"] == active_id
    assert not any(info.proto.title == "No imports yet" for info in app.info)
    list_mock.assert_not_called()
    summary_mock.assert_not_called()


def test_dataset_list_error_does_not_clear_active_selection():
    active_id = str(UUID(int=1))
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            side_effect=RuntimeError("list unavailable"),
        ) as list_mock,
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _new_app(active_dataset_id=active_id).run()
        _select_dataset_view(app)

    assert not app.exception
    assert app.session_state["active_dataset_id"] == active_id
    assert any(
        error.proto.title == "Dataset list unavailable"
        for error in app.error
    )
    list_mock.assert_called_once_with()
    summary_mock.assert_not_called()


def test_dataset_summary_error_does_not_clear_active_selection():
    active_id = str(UUID(int=1))
    datasets = [
        _dataset(active_id, "reviews.csv", "2026-12-01T10:00:00Z")
    ]
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ),
        patch(
            "services.api_client.get_dataset_summary",
            side_effect=RuntimeError("summary unavailable"),
        ) as summary_mock,
    ):
        app = _new_app(active_dataset_id=active_id).run()
        _select_dataset_view(app)

    assert not app.exception
    assert app.session_state["active_dataset_id"] == active_id
    assert any(
        error.proto.title == "Dataset overview unavailable"
        for error in app.error
    )
    summary_mock.assert_called_once_with(active_id)
