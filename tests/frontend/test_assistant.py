import sys
from pathlib import Path
from unittest.mock import patch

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


def _open_assistant(dataset_id: str | None = None) -> AppTest:
    app = AppTest.from_file(
        str(FRONTEND / "app.py"),
        default_timeout=15,
    )
    if dataset_id is not None:
        app.session_state["active_dataset_id"] = dataset_id

    app.run()
    app.switch_page("app_pages/assistant.py").run()
    return app


def test_assistant_shows_filename_and_full_dataset_id():
    dataset_id = "dataset-12345678"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    {
                        "dataset_id": dataset_id,
                        "filename": "customer-reviews.csv",
                    },
                ],
            },
        ) as list_mock,
    ):
        app = _open_assistant(dataset_id)

    assert not app.exception
    list_mock.assert_called_once_with()
    assert "customer-reviews.csv" in [
        element.value for element in app.subheader
    ]
    assert any(
        f"Active dataset ID: `{dataset_id}`" == caption.value
        for caption in app.caption
    )


def test_assistant_falls_back_to_id_when_dataset_is_not_in_list():
    dataset_id = "dataset-12345678"

    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch(
            "services.api_client.list_datasets",
            return_value={
                "datasets": [
                    {
                        "dataset_id": "another-dataset",
                        "filename": "other.csv",
                    },
                ],
            },
        ),
    ):
        app = _open_assistant(dataset_id)

    assert not app.exception
    assert dataset_id in [element.value for element in app.subheader]
    assert any(
        caption.value == "Dataset name unavailable; showing the dataset ID."
        for caption in app.caption
    )


def test_assistant_falls_back_to_id_when_dataset_list_fails():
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
    ):
        app = _open_assistant(dataset_id)

    assert not app.exception
    assert dataset_id in [element.value for element in app.subheader]
    assert any(
        caption.value == "Dataset name unavailable; showing the dataset ID."
        for caption in app.caption
    )


def test_assistant_keeps_empty_state_when_no_dataset_is_active():
    with (
        patch(
            "services.api_client.get_dataset_overview",
            return_value=_dashboard_overview(),
        ),
        patch("services.api_client.list_datasets") as list_mock,
    ):
        app = _open_assistant()

    assert not app.exception
    list_mock.assert_not_called()
    assert "No active dataset" in [
        element.value for element in app.subheader
    ]
    assert app.info
    assert any(link.value == "Import reviews" for link in app.page_link)
