import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"

if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))


def _dashboard_overview() -> dict:
    return {
        "imports": {
            "import_count": 0,
            "unique_content_count": 0,
            "duplicate_import_count": 0,
            "mapping_variant_group_count": 0,
        },
        "records": {
            "total": 0,
            "valid": 0,
            "invalid": 0,
            "valid_percent": 0.0,
        },
        "ratings": {
            "available": False,
            "rated_review_count": 0,
            "average_rating": None,
            "distribution": [],
        },
        "imports_over_time": [],
        "recent_imports": [],
    }


def _dataset_item(
    dataset_id: str,
    *,
    filename: str = "reviews.csv",
    created_at: str = "2026-12-01T10:00:00Z",
    status: str = "completed",
) -> dict:
    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "created_at": created_at,
        "row_count": 12,
        "valid_row_count": 10,
        "invalid_row_count": 2,
        "status": status,
        "content_group": None,
    }


def _dataset_summary(
    dataset_id: str,
    *,
    filename: str = "reviews.csv",
    rating_mapped: bool = True,
    ratings: dict | None = None,
    content_group: dict | None = None,
) -> dict:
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
        "ratings": ratings
        if ratings is not None
        else {
            "available": True,
            "rated_review_count": 2,
            "average_rating": 4.625,
            "distribution": [
                {"rating": 4.25, "review_count": 1},
                {"rating": 4.875, "review_count": 1},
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
    }


@pytest.fixture(autouse=True)
def _mock_default_dataset_list():
    with patch(
        "services.api_client.list_datasets",
        return_value={
            "datasets": [_dataset_item("dataset-12345678")],
        },
    ) as list_mock:
        yield list_mock


def _new_app(active_dataset_id: str | None = None) -> AppTest:
    app = AppTest.from_file(
        str(FRONTEND / "app.py"),
        default_timeout=15,
    )
    if active_dataset_id is not None:
        app.session_state["active_dataset_id"] = active_dataset_id
    return app


def _open_dataset_analytics(app: AppTest) -> AppTest:
    app.run()
    app.switch_page("app_pages/dataset_analytics.py").run()
    return app


def _metrics_by_label(app: AppTest) -> dict[str, str]:
    return {metric.label: metric.value for metric in app.metric}


def test_selected_dataset_uses_shared_selection_and_summary_metrics(
    _mock_default_dataset_list,
):
    dataset_id = "dataset-12345678"
    summary = _dataset_summary(dataset_id)

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=summary,
        ) as summary_mock,
        patch("streamlit.bar_chart") as bar_chart_mock,
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    summary_mock.assert_called_once_with(dataset_id)
    _mock_default_dataset_list.assert_called_once_with()
    assert app.session_state["active_dataset_id"] == dataset_id
    assert "reviews.csv" in [element.value for element in app.subheader]
    assert _metrics_by_label(app) == {
        "Total records": "12",
        "Valid records": "10",
        "Invalid records": "2",
        "Data quality": "83.3%",
        "Average rating": "4.62",
        "Reviews with rating": "2",
    }
    rating_data = bar_chart_mock.call_args.args[0]
    assert rating_data["rating"].tolist() == [4.25, 4.875]
    assert rating_data["review_count"].tolist() == [1, 1]
    assert any(
        "Metrics below describe this import only." in caption.value
        for caption in app.caption
    )
    assert any(
        "Imported Dec 01, 2026 · 10:00 UTC" in caption.value
        for caption in app.caption
    )
    markdown_values = [element.value for element in app.markdown]
    assert {
        "**Rating**",
        "**Product**",
        "**Review date**",
        "**User ID**",
        "**Country**",
        "**Source**",
        ":green-badge[Available]",
        ":gray-badge[Unavailable]",
    }.issubset(markdown_values)


@pytest.mark.parametrize(
    ("average_rating", "expected"),
    [
        (3.75, "3.75"),
        (3.8, "3.80"),
        (4.0, "4.00"),
        (3.8421052631578947, "3.84"),
        (None, "N/A"),
    ],
)
def test_average_rating_is_formatted_to_two_decimal_places(
    average_rating,
    expected,
):
    dataset_id = "dataset-12345678"
    ratings = {
        "available": average_rating is not None,
        "rated_review_count": 1 if average_rating is not None else 0,
        "average_rating": average_rating,
        "distribution": (
            [{"rating": 3.75, "review_count": 1}]
            if average_rating is not None
            else []
        ),
    }

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_dataset_summary(
                dataset_id,
                ratings=ratings,
            ),
        ),
        patch("streamlit.bar_chart"),
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert _metrics_by_label(app)["Average rating"] == expected


def test_no_active_dataset_shows_navigation_without_requesting_summary():
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": []},
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app())

    assert not app.exception
    summary_mock.assert_not_called()
    assert app.info
    assert any(link.value == "Go to dashboard" for link in app.page_link)
    assert any(link.value == "Import reviews" for link in app.page_link)


def test_available_datasets_are_not_selected_without_shared_active_id():
    dataset_id = "dataset-12345678"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": [_dataset_item(dataset_id)]},
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app())

    assert not app.exception
    assert app.selectbox(key="active_dataset_id").value is None
    assert app.session_state["active_dataset_id"] is None
    assert any(
        "Select a completed dataset to view its analytics."
        in message.value
        for message in app.info
    )
    summary_mock.assert_not_called()


def test_selector_filters_completed_datasets_and_disambiguates_names():
    first_id = "import-00000001"
    active_id = "import-00000002"
    datasets = [
        _dataset_item(first_id),
        _dataset_item(active_id),
        _dataset_item(
            "import-00000003",
            filename="processing.csv",
            status="processing",
        ),
    ]

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_dataset_summary(active_id),
        ) as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(active_id))

    assert not app.exception
    selector = app.selectbox(key="active_dataset_id")
    assert selector.value == active_id
    assert selector.options == [
        "reviews.csv · Dec 01, 2026 · 10:00 UTC · …00000001",
        "reviews.csv · Dec 01, 2026 · 10:00 UTC · …00000002",
    ]
    summary_mock.assert_called_once_with(active_id)


def test_changing_dataset_updates_shared_id_and_loads_new_summary():
    first_id = "import-00000001"
    second_id = "import-00000002"
    datasets = [
        _dataset_item(first_id, filename="first.csv"),
        _dataset_item(second_id, filename="second.csv"),
    ]
    summaries = {
        first_id: _dataset_summary(first_id, filename="first.csv"),
        second_id: _dataset_summary(second_id, filename="second.csv"),
    }

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ),
        patch(
            "services.api_client.get_dataset_summary",
            side_effect=summaries.__getitem__,
        ) as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(first_id))
        app.selectbox(key="active_dataset_id").select(second_id).run()

    assert not app.exception
    assert app.session_state["active_dataset_id"] == second_id
    assert summary_mock.call_args_list[-1].args == (second_id,)
    assert "second.csv" in [element.value for element in app.subheader]


def test_no_completed_datasets_shows_empty_state_and_preserves_selection():
    processing_id = "import-processing"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    _dataset_item(processing_id, status="processing"),
                ],
            },
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(processing_id))

    assert not app.exception
    assert app.session_state["active_dataset_id"] == processing_id
    assert not app.selectbox
    assert any(message.title == "No completed datasets" for message in app.info)
    assert any(link.value == "Import reviews" for link in app.page_link)
    summary_mock.assert_not_called()


def test_unavailable_active_dataset_is_preserved_until_user_selects_another():
    unavailable_id = "import-unavailable"
    completed_id = "import-00000001"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [_dataset_item(completed_id)],
            },
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=_dataset_summary(completed_id),
        ) as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(unavailable_id))

        assert app.session_state["active_dataset_id"] == unavailable_id
        assert app.selectbox[0].value is None
        assert any(
            message.title == "Active dataset unavailable"
            for message in app.warning
        )
        summary_mock.assert_not_called()

        app.selectbox[0].select(completed_id).run()

    assert not app.exception
    assert app.session_state["active_dataset_id"] == completed_id
    summary_mock.assert_called_once_with(completed_id)


def test_dataset_list_error_preserves_selection_and_does_not_load_summary():
    dataset_id = "dataset-12345678"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            side_effect=RuntimeError("Could not connect to FastAPI"),
        ),
        patch("services.api_client.get_dataset_summary") as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert app.session_state["active_dataset_id"] == dataset_id
    assert any(
        message.title == "Dataset list unavailable"
        for message in app.error
    )
    summary_mock.assert_not_called()


def test_selection_remains_shared_with_dashboard_and_assistant():
    first_id = "import-00000001"
    second_id = "import-00000002"
    datasets = [
        _dataset_item(first_id, filename="first.csv"),
        _dataset_item(second_id, filename="second.csv"),
    ]
    summaries = {
        first_id: _dataset_summary(first_id, filename="first.csv"),
        second_id: _dataset_summary(second_id, filename="second.csv"),
    }

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": datasets},
        ),
        patch(
            "services.api_client.get_dataset_summary",
            side_effect=summaries.__getitem__,
        ) as summary_mock,
        patch(
            "services.api_client.chat_with_dataset",
            return_value={"answer": "Customers like the product."},
        ) as chat_mock,
    ):
        app = _open_dataset_analytics(_new_app(first_id))
        app.selectbox(key="active_dataset_id").select(second_id).run()

        app.switch_page("app_pages/dashboard.py").run()
        app.segmented_control(key="dashboard_view").set_value(
            "Dataset overview"
        ).run()
        assert app.selectbox(key="dashboard_dataset_selector").value == second_id

        app.switch_page("app_pages/assistant.py").run()
        app.chat_input[0].set_value("What do customers like?").run()

    assert not app.exception
    assert app.session_state["active_dataset_id"] == second_id
    assert summary_mock.call_args_list[-1].args == (second_id,)
    chat_mock.assert_called_once_with(second_id, "What do customers like?")


@pytest.mark.parametrize(
    ("rating_mapped", "expected_caption"),
    [
        (False, "This dataset has no mapped rating field."),
        (
            True,
            "The rating field is mapped, but there are no usable values "
            "for rating statistics.",
        ),
    ],
)
def test_unavailable_ratings_explain_mapping_state(
    rating_mapped,
    expected_caption,
):
    dataset_id = "dataset-12345678"
    summary = _dataset_summary(
        dataset_id,
        rating_mapped=rating_mapped,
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
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=summary,
        ),
        patch("streamlit.bar_chart") as bar_chart_mock,
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert _metrics_by_label(app)["Average rating"] == "N/A"
    assert _metrics_by_label(app)["Reviews with rating"] == "0"
    assert any(
        "No ratings available for this dataset." in message.value
        for message in app.info
    )
    assert any(
        rendered_caption.value == expected_caption
        for rendered_caption in app.caption
    )
    bar_chart_mock.assert_not_called()


def test_dataset_without_duplicate_content_has_clear_state():
    dataset_id = "dataset-12345678"
    summary = _dataset_summary(dataset_id)

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=summary,
        ),
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert any(
        "No other import with matching content was detected."
        in message.value
        for message in app.info
    )
    assert not app.warning


def test_duplicate_group_uses_nested_mapping_variants_and_warns():
    dataset_id = "dataset-12345678"
    summary = _dataset_summary(
        dataset_id,
        content_group={
            "canonical_dataset_id": "canonical-abcdefgh",
            "import_count": 3,
            "match_type": "sha256",
            "mapping_variants": True,
        },
    )

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=summary,
        ),
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert _metrics_by_label(app)["Imports with matching content"] == "3"
    assert any(
        "Canonical dataset ID: canonical-abcdefgh" == caption.value
        for caption in app.caption
    )
    assert any(
        warning.title == "Mapping variations detected"
        for warning in app.warning
    )


def test_duplicate_group_without_mapping_variants_has_no_warning():
    dataset_id = "dataset-12345678"
    summary = _dataset_summary(
        dataset_id,
        content_group={
            "canonical_dataset_id": "canonical-abcdefgh",
            "import_count": 2,
            "match_type": "sha256",
            "mapping_variants": False,
        },
    )

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            return_value=summary,
        ),
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    assert not app.warning


@pytest.mark.parametrize(
    ("error", "expected_title", "expected_element"),
    [
        (
            RuntimeError("API returned HTTP 404: dataset missing"),
            "Dataset not found",
            "error",
        ),
        (
            RuntimeError("API returned HTTP 409: dataset pending"),
            "Dataset unavailable",
            "warning",
        ),
        (
            RuntimeError("Could not connect to FastAPI"),
            "Dataset analytics unavailable",
            "error",
        ),
    ],
)
def test_summary_errors_preserve_selection_and_never_show_metrics(
    error,
    expected_title,
    expected_element,
):
    dataset_id = "dataset-12345678"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.get_dataset_summary",
            side_effect=error,
        ) as summary_mock,
    ):
        app = _open_dataset_analytics(_new_app(dataset_id))

    assert not app.exception
    summary_mock.assert_called_once_with(dataset_id)
    assert app.session_state["active_dataset_id"] == dataset_id
    assert not app.metric
    messages = getattr(app, expected_element)
    assert any(message.title == expected_title for message in messages)
