from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from backend.app import main as main_module


client = TestClient(main_module.app)


def test_health_returns_http_200():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "application": "ReviewOps AI",
        "version": "0.1.0",
    }


def test_database_health_returns_http_200_when_select_succeeds(monkeypatch):
    engine = MagicMock()
    monkeypatch.setattr(main_module, "engine", engine)

    response = client.get("/health/db")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "connected",
    }
    engine.connect.return_value.__enter__.return_value.execute.assert_called_once()


def test_database_health_returns_http_503_on_sqlalchemy_error(monkeypatch):
    engine = MagicMock()
    engine.connect.return_value.__enter__.return_value.execute.side_effect = (
        SQLAlchemyError("database unavailable")
    )
    monkeypatch.setattr(main_module, "engine", engine)

    response = client.get("/health/db")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Database health check failed.",
    }
