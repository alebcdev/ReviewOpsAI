import pandas as pd
import pytest

from backend.app.services.ingestion.normalizer import normalize_dataframe


@pytest.fixture
def dataframe():
    return pd.DataFrame({
        "comentario": ["Excelente", "Malo"],
        "rating": [5, 1],
    })


@pytest.mark.parametrize(
    "mapping",
    [
        pytest.param(
            {"rating": 1},
            id="missing-review-text",
        ),
        pytest.param(
            {"review_text": 5},
            id="out-of-range-position",
        ),
        pytest.param(
            {"review_text": -1},
            id="negative-position",
        ),
        pytest.param(
            {"review_text": 0, "unknown": 1},
            id="unknown-role",
        ),
        pytest.param(
            {"review_text": 0, "rating": 0},
            id="duplicate-position",
        ),
    ],
)
def test_invalid_mappings_raise_value_error(dataframe, mapping):
    with pytest.raises(ValueError):
        normalize_dataframe(dataframe, mapping)