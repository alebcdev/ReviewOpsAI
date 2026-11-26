import sys
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"

if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))

SUPPORTED_ROLES = (
    "review_text",
    "rating",
    "product",
    "review_date",
    "user_id",
    "country",
    "source",
)


def _column(
    position,
    name,
    role,
    *,
    confidence=0.95,
    confidence_level="high_confidence",
    has_conflict=False,
):
    return {
        "column_position": position,
        "original_name": name,
        "normalized_name": name.lower(),
        "suggested_role": role,
        "assigned_role": role,
        "confidence": confidence,
        "confidence_level": confidence_level,
        "detection_method": "column_name",
        "has_conflict": has_conflict,
        "reason": "Column name matches a known synonym.",
    }


def _inspection(ingestion_id, columns, mapping):
    return {
        "ingestion_id": ingestion_id,
        "filename": "reviews.csv",
        "metadata": {
            "row_count": 2,
            "column_count": len(columns),
            "warnings": [],
        },
        "mapping_details": {
            "mapping": {
                role: mapping.get(role)
                for role in SUPPORTED_ROLES
            },
            "columns": columns,
            "available_roles": [
                role for role, position in mapping.items()
                if position is not None
            ],
            "unmapped_roles": [
                role for role, position in mapping.items()
                if position is None
            ],
        },
        "preview": {
            "columns": [
                {
                    "position": column["column_position"],
                    "name": column["original_name"],
                }
                for column in columns
            ],
            "rows": [
                [f"value {position}" for position in range(len(columns))]
            ],
        },
    }


def _open_import_page(inspection):
    app = AppTest.from_file(
        str(FRONTEND / "app.py"),
        default_timeout=15,
    ).run()
    app.session_state["ingestion_result"] = inspection
    app.switch_page("app_pages/import_reviews.py").run()
    return app


def test_automatic_mapping_hides_all_manual_selectors():
    columns = [
        _column(position, role, role)
        for position, role in enumerate(SUPPORTED_ROLES)
    ]
    mapping = {
        role: position
        for position, role in enumerate(SUPPORTED_ROLES)
    }
    inspection = _inspection("all-fields", columns, mapping)

    with patch(
        "services.api_client.check_api_health",
        return_value=(True, "FastAPI is running correctly."),
    ):
        app = _open_import_page(inspection)

    assert not app.exception
    assert len(app.selectbox) == 0
    assert not app.button(key="confirm_ingestion").disabled

    app.toggle(key="review_all_mappings_all-fields").set_value(
        True
    ).run()

    assert not app.exception
    assert len(app.selectbox) == len(SUPPORTED_ROLES)
    assert 0 not in app.selectbox(key="mapping_all-fields_rating").options


def test_dataset_without_rating_leaves_optional_field_unassigned():
    columns = [
        _column(0, "review_text", "review_text"),
        _column(1, "product", "product"),
    ]
    mapping = {"review_text": 0, "product": 1}
    inspection = _inspection("without-rating", columns, mapping)

    with patch(
        "services.api_client.check_api_health",
        return_value=(True, "FastAPI is running correctly."),
    ):
        app = _open_import_page(inspection)

    assert not app.exception
    assert len(app.selectbox) == 0
    assert any(
        "Optional fields not found: Rating" in caption.value
        for caption in app.caption
    )


def test_low_confidence_is_reviewable_but_does_not_block_confirmation():
    columns = [
        _column(
            0,
            "customer_notes",
            "review_text",
            confidence=0.65,
            confidence_level="low_confidence",
        )
    ]
    inspection = _inspection(
        "low-confidence",
        columns,
        {"review_text": 0},
    )

    with patch(
        "services.api_client.check_api_health",
        return_value=(True, "FastAPI is running correctly."),
    ):
        app = _open_import_page(inspection)

    assert not app.exception
    assert any("low confidence (65%)" in warning.value for warning in app.warning)
    assert len(app.selectbox) == 1
    assert not app.button(key="confirm_ingestion").disabled


def test_conflicting_columns_can_be_resolved_without_other_mapping_fields():
    columns = [
        _column(0, "review", "review_text", has_conflict=True),
        _column(1, "review_text", "review_text", has_conflict=True),
        _column(2, "rating", "rating"),
    ]
    inspection = _inspection(
        "conflict",
        columns,
        {"rating": 2},
    )
    confirmation = {
        "dataset_id": "dataset-conflict",
        "status": "completed",
        "row_count": 2,
        "valid_row_count": 2,
        "invalid_row_count": 0,
        "mapping_details": {},
        "summary": {"records_with_warnings": 0},
    }

    with (
        patch(
            "services.api_client.check_api_health",
            return_value=(True, "FastAPI is running correctly."),
        ),
        patch(
            "services.api_client.confirm_ingestion",
            return_value=confirmation,
        ) as confirm_mock,
    ):
        app = _open_import_page(inspection)
        assert not app.exception
        assert len(app.selectbox) == 1
        assert any("More than one column" in item.value for item in app.warning)

        app.selectbox(key="mapping_conflict_review_text").select(1).run()
        assert not app.exception
        assert not app.button(key="confirm_ingestion").disabled

        app.button(key="confirm_ingestion").click().run()
        assert not app.exception
        confirm_mock.assert_called_once_with(
            "conflict",
            {"review_text": 1},
        )

        app.switch_page("app_pages/dashboard.py").run()
        app.switch_page("app_pages/import_reviews.py").run()
        assert not any(
            button.key == "confirm_ingestion"
            for button in app.button
        )
        confirm_mock.assert_called_once()


def test_missing_review_text_requires_manual_assignment():
    columns = [
        _column(
            0,
            "comment_body",
            None,
            confidence=0,
            confidence_level="unclassified",
        ),
        _column(1, "rating", "rating"),
    ]
    inspection = _inspection(
        "missing-review-text",
        columns,
        {"rating": 1},
    )

    with patch(
        "services.api_client.check_api_health",
        return_value=(True, "FastAPI is running correctly."),
    ):
        app = _open_import_page(inspection)
        assert not app.exception
        assert len(app.selectbox) == 1
        assert app.button(key="confirm_ingestion").disabled

        app.selectbox(
            key="mapping_missing-review-text_review_text"
        ).select(0).run()

        assert not app.exception
        assert not app.button(key="confirm_ingestion").disabled
