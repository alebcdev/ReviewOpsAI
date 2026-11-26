from backend.app.services.ingestion.mapper import build_column_mapping
from backend.app.services.ingestion.role_detector import (
    detect_column_roles,
)


def test_content_detection_exposes_low_confidence_for_review_text():
    profiles = [
        {
            "column_position": 0,
            "column_name": "customer_notes",
            "semantic_type": "text",
            "non_null_count": 4,
            "average_length": 25,
            "unique_count": 2,
            "sample_values": [
                "A lengthy customer comment",
                "Another lengthy customer comment",
            ],
        }
    ]

    detections = detect_column_roles(profiles)
    mapping = build_column_mapping(detections)

    assert detections[0]["suggested_role"] == "review_text"
    assert detections[0]["confidence"] == 0.65
    assert detections[0]["confidence_level"] == "low_confidence"
    assert detections[0]["has_conflict"] is False
    assert mapping["review_text"] == 0


def test_multiple_candidates_are_marked_as_conflict_and_not_mapped():
    profiles = [
        {
            "column_position": 0,
            "column_name": "rating",
            "semantic_type": "numeric",
            "non_null_count": 2,
            "average_length": None,
            "unique_count": 2,
            "sample_values": ["4", "5"],
        },
        {
            "column_position": 1,
            "column_name": "stars",
            "semantic_type": "numeric",
            "non_null_count": 2,
            "average_length": None,
            "unique_count": 2,
            "sample_values": ["4", "5"],
        },
    ]

    detections = detect_column_roles(profiles)
    mapping = build_column_mapping(detections)

    assert [detection["suggested_role"] for detection in detections] == [
        "rating",
        "rating",
    ]
    assert all(detection["has_conflict"] for detection in detections)
    assert all(detection["confidence_level"] == "high_confidence" for detection in detections)
    assert mapping["rating"] is None
