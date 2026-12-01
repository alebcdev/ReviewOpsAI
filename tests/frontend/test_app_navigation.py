import ast
import sys
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"

if str(FRONTEND) not in sys.path:
    sys.path.insert(0, str(FRONTEND))


def test_navigation_menu_order_matches_requested_order():
    app_tree = ast.parse(
        (FRONTEND / "app.py").read_text(encoding="utf-8")
    )
    navigation_call = next(
        node
        for node in ast.walk(app_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "st"
        and node.func.attr == "navigation"
    )
    registered_pages = []
    for page_call in navigation_call.args[0].elts:
        page_path = ast.literal_eval(page_call.args[0])
        title = next(
            ast.literal_eval(keyword.value)
            for keyword in page_call.keywords
            if keyword.arg == "title"
        )
        registered_pages.append((title, page_path))

    assert registered_pages == [
        ("Import reviews", "app_pages/import_reviews.py"),
        ("Dashboard", "app_pages/dashboard.py"),
        ("Dataset analytics", "app_pages/dataset_analytics.py"),
        ("AI assistant", "app_pages/assistant.py"),
    ]
    default_pages = [
        ast.literal_eval(
            next(
                keyword.value
                for keyword in page_call.keywords
                if keyword.arg == "title"
            )
        )
        for page_call in navigation_call.args[0].elts
        if any(
            keyword.arg == "default"
            and ast.literal_eval(keyword.value) is True
            for keyword in page_call.keywords
        )
    ]
    assert default_pages == ["Dashboard"]


def test_import_confirmation_and_chat_state_survive_navigation():
    dataset_id = "dataset-123"
    ingestion_id = "ingestion-123"
    inspection = {
        "ingestion_id": ingestion_id,
        "filename": "reviews.csv",
        "metadata": {},
        "mapping_details": {
            "mapping": {
                "review_text": 0,
                "rating": 1,
                "product": None,
                "review_date": None,
                "user_id": None,
                "country": None,
                "source": None,
            },
            "columns": [
                {
                    "column_position": 0,
                    "original_name": "review_text",
                },
                {
                    "column_position": 1,
                    "original_name": "rating",
                },
            ],
        },
        "preview": {
            "columns": [
                {"position": 0, "name": "review_text"},
                {"position": 1, "name": "rating"},
            ],
            "rows": [["Great product", 5]],
        },
    }
    confirmation = {
        "dataset_id": dataset_id,
        "status": "completed",
        "row_count": 1,
        "valid_row_count": 1,
        "invalid_row_count": 0,
        "mapping_details": {},
        "summary": {},
    }

    with (
        patch(
            "services.api_client.check_api_health",
            return_value=(True, "FastAPI is running correctly."),
        ),
        patch(
            "services.api_client.upload_csv",
            return_value=inspection,
        ) as upload_mock,
        patch(
            "services.api_client.confirm_ingestion",
            return_value=confirmation,
        ) as confirm_mock,
        patch(
            "services.api_client.list_datasets",
            return_value={"datasets": []},
        ),
        patch(
            "services.api_client.chat_with_dataset",
            return_value={"answer": "Customers like the product."},
        ) as chat_mock,
    ):
        app = AppTest.from_file(
            str(FRONTEND / "app.py"),
            default_timeout=15,
        ).run()
        assert not app.exception

        app.switch_page("app_pages/dataset_analytics.py").run()
        assert not app.exception
        app.switch_page("app_pages/import_reviews.py").run()
        app.file_uploader[0].upload(
            "reviews.csv",
            b"review_text,rating\nGreat product,5\n",
        ).run()
        assert not app.exception
        assert app.session_state["pending_csv"]["filename"] == "reviews.csv"

        app.switch_page("app_pages/dashboard.py").run()
        assert not app.exception
        assert app.session_state["pending_csv"]["content"] == (
            b"review_text,rating\nGreat product,5\n"
        )

        app.switch_page("app_pages/import_reviews.py").run()
        app.button(key="inspect_csv").click().run()
        assert not app.exception
        upload_mock.assert_called_once_with(
            "reviews.csv",
            b"review_text,rating\nGreat product,5\n",
        )
        assert app.session_state["ingestion_result"] == inspection

        app.toggle(
            key=f"review_all_mappings_{ingestion_id}"
        ).set_value(True).run()
        app.selectbox(key=f"mapping_{ingestion_id}_rating").select(
            "Not assigned"
        ).run()
        app.selectbox(key=f"mapping_{ingestion_id}_review_text").select(
            1
        ).run()
        app.selectbox(key=f"mapping_{ingestion_id}_rating").select(
            0
        ).run()
        app.switch_page("app_pages/dashboard.py").run()
        app.switch_page("app_pages/import_reviews.py").run()
        assert app.session_state[f"mapping_{ingestion_id}_rating"] == 0
        assert app.session_state[f"mapping_{ingestion_id}_review_text"] == 1

        app.button(key="confirm_ingestion").click().run()
        assert not app.exception
        assert app.session_state["ingestion_confirmation"][ingestion_id] == (
            confirmation
        )
        assert app.session_state["active_dataset_id"] == dataset_id
        confirm_mock.assert_called_once_with(
            ingestion_id,
            {"review_text": 1, "rating": 0},
        )

        app.switch_page("app_pages/dashboard.py").run()
        app.switch_page("app_pages/import_reviews.py").run()
        assert not any(
            button.key == "confirm_ingestion"
            for button in app.button
        )
        confirm_mock.assert_called_once()

        app.session_state["chat_history_other-dataset"] = [
            {"role": "assistant", "content": "Other dataset response."}
        ]
        app.switch_page("app_pages/assistant.py").run()
        assert not app.exception
        assert not any(
            message.content == "Other dataset response."
            for message in app.markdown
        )

        app.chat_input[0].set_value("What do customers like?").run()
        assert not app.exception
        chat_mock.assert_called_once_with(
            dataset_id,
            "What do customers like?",
        )
        assert app.session_state[f"chat_history_{dataset_id}"] == [
            {
                "role": "user",
                "content": "What do customers like?",
            },
            {
                "role": "assistant",
                "content": "Customers like the product.",
            },
        ]
