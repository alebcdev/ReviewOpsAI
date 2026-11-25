import json
import os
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
