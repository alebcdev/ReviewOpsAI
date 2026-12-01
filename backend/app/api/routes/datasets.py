from datetime import date, datetime
from uuid import UUID
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.db.models import Dataset
from backend.app.db.session import get_db
from backend.app.services.analytics.dataset_dashboard import (
    content_groups_for_datasets,
    get_dataset_dashboard_summary,
    get_global_dataset_overview,
)


router = APIRouter(
    prefix="/api/v1/datasets",
    tags=["Datasets"],
)


class ContentGroup(BaseModel):
    canonical_dataset_id: UUID
    import_count: int
    match_type: Literal["sha256"]
    mapping_variants: bool


class DatasetListItem(BaseModel):
    dataset_id: UUID
    filename: str
    created_at: datetime
    row_count: int
    valid_row_count: int
    invalid_row_count: int
    status: str
    content_group: ContentGroup | None = None


class DatasetListResponse(BaseModel):
    datasets: list[DatasetListItem]


class ImportMetrics(BaseModel):
    import_count: int
    unique_content_count: int
    duplicate_import_count: int
    mapping_variant_group_count: int


class RecordMetrics(BaseModel):
    total: int
    valid: int
    invalid: int
    valid_percent: float


class RatingDistributionItem(BaseModel):
    rating: float
    review_count: int


class RatingMetrics(BaseModel):
    available: bool
    rated_review_count: int
    average_rating: float | None
    distribution: list[RatingDistributionItem]


class ImportPeriod(BaseModel):
    period: date
    import_count: int
    unique_content_count: int


class DatasetOverviewResponse(BaseModel):
    imports: ImportMetrics
    records: RecordMetrics
    ratings: RatingMetrics
    imports_over_time: list[ImportPeriod]
    recent_imports: list[DatasetListItem]


class AvailableFields(BaseModel):
    rating: bool
    product: bool
    review_date: bool
    user_id: bool
    country: bool
    source: bool


class DatasetSummaryResponse(BaseModel):
    dataset_id: UUID
    filename: str
    created_at: datetime
    status: str
    records: RecordMetrics
    ratings: RatingMetrics
    available_fields: AvailableFields
    content_group: ContentGroup | None
    mapping_variants: bool


@router.get("", response_model=DatasetListResponse)
def list_datasets(db: Session = Depends(get_db)):
    statement = select(Dataset).order_by(
        Dataset.created_at.desc(),
        Dataset.id.desc(),
    )

    try:
        datasets = db.scalars(statement).all()
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve datasets.",
        ) from error

    content_groups = content_groups_for_datasets(datasets)

    return {
        "datasets": [
            DatasetListItem(
                dataset_id=dataset.id,
                filename=dataset.filename,
                created_at=dataset.created_at,
                row_count=dataset.row_count,
                valid_row_count=dataset.valid_row_count,
                invalid_row_count=dataset.invalid_row_count,
                status=dataset.status,
                content_group=content_groups.get(dataset.file_hash),
            )
            for dataset in datasets
        ]
    }


@router.get("/overview", response_model=DatasetOverviewResponse)
def dataset_overview(db: Session = Depends(get_db)):
    try:
        return get_global_dataset_overview(db)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the dataset overview.",
        ) from error


@router.get(
    "/{dataset_id}/summary",
    response_model=DatasetSummaryResponse,
)
def dataset_summary(
    dataset_id: UUID,
    db: Session = Depends(get_db),
):
    try:
        dataset = db.get(Dataset, dataset_id)
        if dataset is None:
            raise HTTPException(
                status_code=404,
                detail="Dataset not found.",
            )

        if dataset.status != "completed":
            raise HTTPException(
                status_code=409,
                detail="Dataset is not available for analysis.",
            )

        return get_dataset_dashboard_summary(db, dataset)

    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve the dataset summary.",
        ) from error
