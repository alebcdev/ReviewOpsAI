from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from backend.app.core.config import settings
from backend.app.services.ingestion.pipeline import prepare_ingestion


router = APIRouter(
    prefix="/api/v1/ingestions",
    tags=["Ingestion"],
)

MAX_UPLOAD_SIZE = 25 * 1024 * 1024
CHUNK_SIZE = 1024 * 1024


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
        raise

    except ValueError as exc:
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception:
        file_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()