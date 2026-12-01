import json
import os
from datetime import date, datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

API_BASE_URL = os.getenv(
    "REVIEWOPS_API_URL",
    "http://api:8000",
)


def check_api_health() -> tuple[bool, str]:
    """Checks whether the FastAPI backend is available."""

    url = f"{API_BASE_URL.rstrip('/')}/health"

    try:
        with urlopen(url, timeout=5) as response:
            data = json.loads(response.read().decode("utf-8"))

        if data.get("status") == "ok":
            return True, "FastAPI is running correctly."

        return False, "FastAPI returned an unexpected status."

    except HTTPError as error:
        return False, f"API returned HTTP {error.code}."

    except (URLError, TimeoutError) as error:
        return False, f"Could not connect to FastAPI: {error}"

    except (json.JSONDecodeError, UnicodeDecodeError):
        return False, "FastAPI returned an invalid response."


def upload_csv(filename: str, file_content: bytes) -> dict:
    """
    Uploads a CSV file to FastAPI and returns its inspection results.
    """

    boundary = f"----ReviewOpsBoundary{uuid4().hex}"

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: text/csv\r\n\r\n"
    ).encode("utf-8")

    body += file_content
    body += f"\r\n--{boundary}--\r\n".encode("utf-8")

    request = Request(
        url=f"{API_BASE_URL.rstrip('/')}/api/v1/ingestions",
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API returned HTTP {error.code}: {detail}"
        ) from error

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Could not connect to FastAPI: {error}"
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(
            "FastAPI returned an invalid response."
        ) from error


def confirm_ingestion(
    ingestion_id: str,
    manual_corrections: dict[str, int | None],
) -> dict:
    """
    Confirms an ingestion and persists the normalized reviews.
    """

    body = json.dumps(manual_corrections).encode("utf-8")

    request = Request(
        url=(
            f"{API_BASE_URL.rstrip('/')}"
            f"/api/v1/ingestions/{ingestion_id}/confirm"
        ),
        data=body,
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API returned HTTP {error.code}: {detail}"
        ) from error

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Could not connect to FastAPI: {error}"
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(
            "FastAPI returned an invalid response."
        ) from error


def _get_json(url: str, *, timeout: int) -> object:
    request = Request(url=url, method="GET")

    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API returned HTTP {error.code}: {detail}"
        ) from error

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Could not connect to FastAPI: {error}"
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(
            "FastAPI returned an invalid response."
        ) from error


def _is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def _is_iso_date(value: object) -> bool:
    if not isinstance(value, str):
        return False

    try:
        date.fromisoformat(value)
    except ValueError:
        return False

    return True


def _is_iso_datetime(value: object) -> bool:
    if not isinstance(value, str):
        return False

    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False

    return True


def _has_fields(
    value: object,
    field_types: dict[str, type | tuple[type, ...]],
) -> bool:
    return isinstance(value, dict) and all(
        field in value and isinstance(value[field], expected_type)
        for field, expected_type in field_types.items()
    )


def _is_content_group(value: object) -> bool:
    if value is None:
        return True

    return (
        _has_fields(
            value,
            {
                "canonical_dataset_id": str,
                "import_count": int,
                "match_type": str,
                "mapping_variants": bool,
            },
        )
        and _is_integer(value["import_count"])
    )


def _is_dataset_import(value: object) -> bool:
    return (
        _has_fields(
            value,
            {
                "dataset_id": str,
                "filename": str,
                "created_at": str,
                "row_count": int,
                "valid_row_count": int,
                "invalid_row_count": int,
                "status": str,
            },
        )
        and all(
            _is_integer(value[field])
            for field in (
                "row_count",
                "valid_row_count",
                "invalid_row_count",
            )
        )
        and _is_iso_datetime(value["created_at"])
        and "content_group" in value
        and _is_content_group(value["content_group"])
    )


def _is_rating_metrics(value: object) -> bool:
    if not _has_fields(
        value,
        {
            "available": bool,
            "rated_review_count": int,
            "distribution": list,
        },
    ):
        return False

    if "average_rating" not in value:
        return False

    if not _is_integer(value["rated_review_count"]):
        return False

    average_rating = value.get("average_rating")
    if average_rating is not None and not _is_number(average_rating):
        return False

    return all(
        _has_fields(
            item,
            {
                "rating": (int, float),
                "review_count": int,
            },
        )
        and _is_number(item["rating"])
        and _is_integer(item["review_count"])
        for item in value["distribution"]
    )


def _is_record_metrics(value: object) -> bool:
    return (
        _has_fields(
            value,
            {
                "total": int,
                "valid": int,
                "invalid": int,
                "valid_percent": (int, float),
            },
        )
        and all(
            _is_integer(value[field])
            for field in ("total", "valid", "invalid")
        )
        and _is_number(value["valid_percent"])
    )


def _is_dataset_overview(value: object) -> bool:
    if not isinstance(value, dict):
        return False

    imports = value.get("imports")
    if not _has_fields(
        imports,
        {
            "import_count": int,
            "unique_content_count": int,
            "duplicate_import_count": int,
            "mapping_variant_group_count": int,
        },
    ) or not all(
        _is_integer(imports[field])
        for field in (
            "import_count",
            "unique_content_count",
            "duplicate_import_count",
            "mapping_variant_group_count",
        )
    ):
        return False

    imports_over_time = value.get("imports_over_time")
    return (
        _is_record_metrics(value.get("records"))
        and _is_rating_metrics(value.get("ratings"))
        and isinstance(imports_over_time, list)
        and all(
            _has_fields(
                item,
                {
                    "period": str,
                    "import_count": int,
                    "unique_content_count": int,
                },
            )
            and _is_iso_date(item["period"])
            and _is_integer(item["import_count"])
            and _is_integer(item["unique_content_count"])
            for item in imports_over_time
        )
        and isinstance(value.get("recent_imports"), list)
        and all(
            _is_dataset_import(item)
            for item in value["recent_imports"]
        )
    )


def _is_dataset_summary(value: object) -> bool:
    if not _has_fields(
        value,
        {
            "dataset_id": str,
            "filename": str,
            "created_at": str,
            "status": str,
            "available_fields": dict,
            "mapping_variants": bool,
        },
    ):
        return False

    available_fields = value["available_fields"]
    return (
        _is_iso_datetime(value["created_at"])
        and _is_record_metrics(value.get("records"))
        and _is_rating_metrics(value.get("ratings"))
        and _has_fields(
            available_fields,
            {
                "rating": bool,
                "product": bool,
                "review_date": bool,
                "user_id": bool,
                "country": bool,
                "source": bool,
            },
        )
        and "content_group" in value
        and _is_content_group(value["content_group"])
    )


def list_datasets() -> dict:
    """Returns the persisted datasets from FastAPI."""

    data = _get_json(
        f"{API_BASE_URL.rstrip('/')}/api/v1/datasets",
        timeout=30,
    )

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("datasets"), list)
        or any(not isinstance(dataset, dict) for dataset in data["datasets"])
    ):
        raise RuntimeError("FastAPI returned an invalid dataset list.")

    return data


def get_dataset_overview() -> dict:
    """Returns deterministic global metrics for completed datasets."""

    data = _get_json(
        f"{API_BASE_URL.rstrip('/')}/api/v1/datasets/overview",
        timeout=30,
    )
    if not _is_dataset_overview(data):
        raise RuntimeError(
            "FastAPI returned an invalid dataset overview."
        )

    return data


def get_dataset_summary(dataset_id: str) -> dict:
    """Returns metrics for one completed dataset."""

    data = _get_json(
        f"{API_BASE_URL.rstrip('/')}"
        f"/api/v1/datasets/{dataset_id}/summary",
        timeout=30,
    )
    if not _is_dataset_summary(data):
        raise RuntimeError(
            "FastAPI returned an invalid dataset summary."
        )

    return data


def chat_with_dataset(dataset_id: str, message: str) -> dict:
    """
    Sends a question to the AI agent for a confirmed dataset.
    """

    body = json.dumps({
        "message": message,
    }).encode("utf-8")

    request = Request(
        url=(
            f"{API_BASE_URL.rstrip('/')}"
            f"/api/v1/datasets/{dataset_id}/chat"
        ),
        data=body,
        headers={
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))

    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API returned HTTP {error.code}: {detail}"
        ) from error

    except (URLError, TimeoutError) as error:
        raise RuntimeError(
            f"Could not connect to FastAPI: {error}"
        ) from error

    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise RuntimeError(
            "FastAPI returned an invalid response."
        ) from error
