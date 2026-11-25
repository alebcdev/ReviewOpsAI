import hashlib
import json
from uuid import UUID, uuid4

from fastapi import APIRouter, Body, Depends, File, HTTPException, UploadFile
from pydantic import StrictInt
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import settings
from backend.app.db.models import Dataset
from backend.app.db.session import get_db
from backend.app.services.ingestion.pipeline import (
    prepare_ingestion,
    confirm_ingestion as confirm_ingestion_pipeline,
)
from backend.app.services.ingestion.persistence import persist_ingestion


router = APIRouter(
    prefix="/api/v1/ingestions",
    tags=["Ingestion"],
)

MAX_UPLOAD_SIZE = 25 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


def _calculate_file_hash(file_path) -> str:
    """Calculate the SHA-256 hash of an uploaded file."""

    digest = hashlib.sha256()

    with file_path.open("rb") as source:
        while chunk := source.read(CHUNK_SIZE):
            digest.update(chunk)

    return digest.hexdigest()


@router.post("")
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload a CSV file and prepare it for review ingestion.
    """

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="A filename is required.",
        )

    original_filename = file.filename.replace("\\", "/").split("/")[-1]

    if not original_filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=415,
            detail="Only CSV files are supported.",
        )

    ingestion_id = str(uuid4())
    file_path = settings.uploads_dir / f"{ingestion_id}.csv"
    metadata_path = settings.uploads_dir / f"{ingestion_id}.json"

    total_size = 0

    try:
        settings.uploads_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        with file_path.open("wb") as destination:
            while True:
                chunk = await file.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_UPLOAD_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="The uploaded file exceeds the 25 MB limit.",
                    )

                destination.write(chunk)

        if total_size == 0:
            raise HTTPException(
                status_code=400,
                detail="The uploaded file is empty.",
            )

        ingestion = await run_in_threadpool(
            prepare_ingestion,
            file_path,
        )

        metadata = ingestion["metadata"]
        metadata["filename"] = original_filename

        metadata_path.write_text(
            json.dumps({"filename": original_filename}),
            encoding="utf-8",
        )

        return {
            "ingestion_id": ingestion_id,
            "filename": original_filename,
            "metadata": metadata,
            "profiles": ingestion["profiles"],
            "detections": ingestion["detections"],
            "mapping_details": ingestion["mapping_details"],
            "preview": ingestion["preview"],
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
        raise

    except ValueError as exc:
        file_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception:
        file_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()


@router.post("/{ingestion_id}/confirm", status_code=201)
def confirm_uploaded_ingestion(
    ingestion_id: UUID,
    manual_corrections: dict[str, StrictInt | None] = Body(
        default_factory=dict,
    ),
    db: Session = Depends(get_db),
):
    """
    Confirm a prepared CSV ingestion and persist it in PostgreSQL.
    """

    file_path = settings.uploads_dir / f"{ingestion_id}.csv"
    metadata_path = settings.uploads_dir / f"{ingestion_id}.json"

    if not file_path.is_file() or not metadata_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Ingestion not found or already confirmed.",
        )

    try:
        stored_metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        original_filename = stored_metadata["filename"]

        prepared = prepare_ingestion(file_path)

        confirmed = confirm_ingestion_pipeline(
            prepared,
            manual_corrections=manual_corrections,
        )

        metadata = prepared["metadata"]
        metadata["filename"] = original_filename

        file_hash = _calculate_file_hash(file_path)

        dataset = persist_ingestion(
            db,
            filename=original_filename,
            file_hash=file_hash,
            ingestion=confirmed,
            csv_metadata=metadata,
            original_columns=metadata.get("original_columns", []),
            column_profile=prepared["profiles"],
        )

        response = {
            "dataset_id": str(dataset.id),
            "filename": dataset.filename,
            "status": dataset.status,
            "row_count": dataset.row_count,
            "valid_row_count": dataset.valid_row_count,
            "invalid_row_count": dataset.invalid_row_count,
            "mapping_details": confirmed["mapping_details"],
            "summary": confirmed["summary"],
        }

        file_path.unlink(missing_ok=True)
        metadata_path.unlink(missing_ok=True)

        return response

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc