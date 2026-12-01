import io
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

import pytest


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"

if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))

from services import api_client


class FakeResponse:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return self.body


def _content_group(*, variants: bool = False):
    return {
        "canonical_dataset_id": "canonical-id",
        "import_count": 2,
        "match_type": "sha256",
        "mapping_variants": variants,
    }


def _dataset(dataset_id: str = "dataset-id"):
    return {
        "dataset_id": dataset_id,
        "filename": "reviews.csv",
        "created_at": "2026-12-01T10:00:00Z",
        "row_count": 12,
        "valid_row_count": 10,
        "invalid_row_count": 2,
        "status": "completed",
        "content_group": _content_group(variants=True),
    }


def _rating_metrics():
    return {
        "available": True,
        "rated_review_count": 2,
        "average_rating": 4.625,
        "distribution": [
            {"rating": 4.25, "review_count": 1},
            {"rating": 5.0, "review_count": 1},
        ],
    }


def _overview():
    return {
        "imports": {
            "import_count": 3,
            "unique_content_count": 2,
            "duplicate_import_count": 1,
            "mapping_variant_group_count": 1,
        },
        "records": {
            "total": 18,
            "valid": 16,
            "invalid": 2,
            "valid_percent": 88.8888888889,
        },
        "ratings": _rating_metrics(),
        "imports_over_time": [
            {
                "period": "2026-11-30",
                "import_count": 1,
                "unique_content_count": 1,
            }
        ],
        "recent_imports": [_dataset()],
    }


def _summary():
    return {
        "dataset_id": "dataset-id",
        "filename": "reviews.csv",
        "created_at": "2026-12-01T10:00:00Z",
        "status": "completed",
        "records": {
            "total": 12,
            "valid": 10,
            "invalid": 2,
            "valid_percent": 83.3333333333,
        },
        "ratings": _rating_metrics(),
        "available_fields": {
            "rating": True,
            "product": True,
            "review_date": False,
            "user_id": False,
            "country": True,
            "source": False,
        },
        "content_group": _content_group(variants=True),
        "mapping_variants": True,
    }


@pytest.mark.parametrize(
    ("function", "payload", "expected_url"),
    [
        (
            api_client.get_dataset_overview,
            _overview(),
            "http://reviewops.test/api/v1/datasets/overview",
        ),
        (
            lambda: api_client.get_dataset_summary("dataset-id"),
            _summary(),
            "http://reviewops.test/api/v1/datasets/dataset-id/summary",
        ),
    ],
)
def test_analytics_getters_use_expected_get_url_and_timeout(
    function,
    payload,
    expected_url,
):
    with (
        patch.object(
            api_client,
            "API_BASE_URL",
            "http://reviewops.test/",
        ),
        patch.object(
            api_client,
            "urlopen",
            return_value=FakeResponse(json.dumps(payload).encode("utf-8")),
        ) as urlopen_mock,
    ):
        result = function()

    request = urlopen_mock.call_args.args[0]
    assert request.full_url == expected_url
    assert request.get_method() == "GET"
    assert urlopen_mock.call_args.kwargs["timeout"] == 30
    assert result == payload


@pytest.mark.parametrize(
    ("function", "url"),
    [
        (
            api_client.get_dataset_overview,
            "http://reviewops.test/api/v1/datasets/overview",
        ),
        (
            lambda: api_client.get_dataset_summary("dataset-id"),
            "http://reviewops.test/api/v1/datasets/dataset-id/summary",
        ),
    ],
)
def test_analytics_getters_raise_runtime_error_for_http_errors(function, url):
    error = HTTPError(
        url,
        503,
        "Service unavailable",
        {},
        io.BytesIO(b'{"detail":"database unavailable"}'),
    )
    with patch.object(api_client, "urlopen", side_effect=error):
        with pytest.raises(RuntimeError, match="API returned HTTP 503"):
            function()


@pytest.mark.parametrize(
    "function",
    [
        api_client.get_dataset_overview,
        lambda: api_client.get_dataset_summary("dataset-id"),
    ],
)
def test_analytics_getters_raise_runtime_error_for_invalid_json(function):
    with patch.object(
        api_client,
        "urlopen",
        return_value=FakeResponse(b"{not-json"),
    ):
        with pytest.raises(
            RuntimeError,
            match="FastAPI returned an invalid response",
        ):
            function()


@pytest.mark.parametrize(
    ("function", "payload", "message"),
    [
        (
            api_client.get_dataset_overview,
            {"imports": []},
            "invalid dataset overview",
        ),
        (
            api_client.get_dataset_overview,
            {
                **_overview(),
                "records": {**_overview()["records"], "total": True},
            },
            "invalid dataset overview",
        ),
        (
            api_client.get_dataset_overview,
            {
                **_overview(),
                "ratings": {
                    key: value
                    for key, value in _overview()["ratings"].items()
                    if key != "average_rating"
                },
            },
            "invalid dataset overview",
        ),
        (
            api_client.get_dataset_overview,
            {
                **_overview(),
                "imports_over_time": [
                    {
                        "period": "not-a-date",
                        "import_count": 1,
                        "unique_content_count": 1,
                    }
                ],
            },
            "invalid dataset overview",
        ),
        (
            lambda: api_client.get_dataset_summary("dataset-id"),
            {"dataset_id": "dataset-id"},
            "invalid dataset summary",
        ),
    ],
)
def test_analytics_getters_reject_malformed_responses(
    function,
    payload,
    message,
):
    with patch.object(
        api_client,
        "urlopen",
        return_value=FakeResponse(json.dumps(payload).encode("utf-8")),
    ):
        with pytest.raises(RuntimeError, match=message):
            function()
