from uuid import UUID

from langchain.tools import tool

from backend.app.db.session import SessionLocal
from backend.app.services.analytics.review_tools import (
    get_dataset_info as _get_dataset_info,
    get_review_count as _get_review_count,
    get_rating_statistics as _get_rating_statistics,
    get_rating_distribution as _get_rating_distribution,
    get_reviews as _get_reviews,
)


def build_review_tools(dataset_id: str | UUID) -> list:
    """
    Build LangChain tools restricted to one backend-selected dataset.

    The dataset ID is captured by the factory and is never exposed
    as an argument to the language model.
    """

    fixed_dataset_id = str(dataset_id)

    def execute(operation, **kwargs) -> dict:
        """Execute an analytical operation using a short-lived DB session."""
        try:
            with SessionLocal() as db:
                return operation(db, fixed_dataset_id, **kwargs)
        except ValueError as exc:
            return {"error": str(exc)}

    @tool
    def get_dataset_info() -> dict:
        """Get dataset metadata and the analytical capabilities available."""
        return execute(_get_dataset_info)

    @tool
    def get_review_count() -> dict:
        """Get the total number of valid reviews in the dataset."""
        return execute(_get_review_count)

    @tool
    def get_rating_statistics() -> dict:
        """Calculate the average, minimum, maximum and count of ratings."""
        return execute(_get_rating_statistics)

    @tool
    def get_rating_distribution() -> dict:
        """Get the number of reviews for each rating value."""
        return execute(_get_rating_distribution)

    @tool
    def get_reviews(limit: int = 10, offset: int = 0) -> dict:
        """Retrieve a page of reviews. Limit must be between 1 and 100."""
        return execute(
            _get_reviews,
            limit=limit,
            offset=offset,
        )

    return [
        get_dataset_info,
        get_review_count,
        get_rating_statistics,
        get_rating_distribution,
        get_reviews,
    ]