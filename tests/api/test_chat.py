from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.app.api.routes import chat as chat_module
from backend.app.main import app
from backend.app.db.session import get_db


client = TestClient(app)


@pytest.fixture
def fake_db():
    dataset = SimpleNamespace(
        id=uuid4(),
        status="completed",
    )

    class FakeDB:
        def get(self, model, dataset_id):
            if str(dataset_id) == str(dataset.id):
                return dataset
            return None

    db = FakeDB()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    yield db, dataset

    app.dependency_overrides.clear()


def test_chat_returns_agent_answer(monkeypatch, fake_db):
    db, dataset = fake_db

    def fake_run_agent(dataset_id, message):
        assert dataset_id == str(dataset.id)
        assert message == "How many reviews are available?"
        return "There are 4 reviews."

    monkeypatch.setattr(
        chat_module,
        "_run_agent",
        fake_run_agent,
    )

    response = client.post(
        f"/api/v1/datasets/{dataset.id}/chat",
        json={"message": "How many reviews are available?"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "dataset_id": str(dataset.id),
        "answer": "There are 4 reviews.",
    }


def test_chat_returns_404_when_dataset_does_not_exist(fake_db):
    response = client.post(
        f"/api/v1/datasets/{uuid4()}/chat",
        json={"message": "How many reviews are available?"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Dataset not found."


def test_chat_returns_409_when_dataset_is_not_completed(fake_db):
    db, dataset = fake_db
    dataset.status = "processing"

    response = client.post(
        f"/api/v1/datasets/{dataset.id}/chat",
        json={"message": "Analyze this dataset."},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Dataset is not available for analysis."
    )


def test_chat_rejects_empty_message(fake_db):
    db, dataset = fake_db

    response = client.post(
        f"/api/v1/datasets/{dataset.id}/chat",
        json={"message": "   "},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "The question cannot be empty."
    )


def test_chat_rejects_missing_message(fake_db):
    db, dataset = fake_db

    response = client.post(
        f"/api/v1/datasets/{dataset.id}/chat",
        json={},
    )

    assert response.status_code == 422


def test_chat_returns_502_when_agent_fails(monkeypatch, fake_db):
    db, dataset = fake_db

    def fake_run_agent(dataset_id, message):
        raise RuntimeError("Gemini connection failed.")

    monkeypatch.setattr(
        chat_module,
        "_run_agent",
        fake_run_agent,
    )

    response = client.post(
        f"/api/v1/datasets/{dataset.id}/chat",
        json={"message": "Analyze this dataset."},
    )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "The AI agent could not process the question."
    )