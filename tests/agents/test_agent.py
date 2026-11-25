from types import SimpleNamespace

import pytest

from backend.app.agents import agent as agent_module


def test_build_review_agent(monkeypatch):
    captured = {}

    fake_tools = ["tool_1", "tool_2"]
    fake_agent = object()

    monkeypatch.setattr(
        agent_module,
        "settings",
        SimpleNamespace(
            llm_api_key="test-api-key",
            llm_model="test-model",
        ),
    )

    def fake_chat_model(**kwargs):
        captured["model_config"] = kwargs
        return "fake_model"

    def fake_build_tools(dataset_id):
        captured["dataset_id"] = dataset_id
        return fake_tools

    def fake_create_react_agent(model, tools, prompt):
        captured["model"] = model
        captured["tools"] = tools
        captured["prompt"] = prompt
        return fake_agent

    monkeypatch.setattr(
        agent_module,
        "ChatGoogleGenerativeAI",
        fake_chat_model,
    )

    monkeypatch.setattr(
        agent_module,
        "build_review_tools",
        fake_build_tools,
    )

    monkeypatch.setattr(
        agent_module,
        "create_react_agent",
        fake_create_react_agent,
    )

    dataset_id = "5117c1a1-f1c2-46cd-b556-94e311d980c3"

    result = agent_module.build_review_agent(dataset_id)

    assert result is fake_agent
    assert captured["dataset_id"] == dataset_id
    assert captured["model"] == "fake_model"
    assert captured["tools"] == fake_tools

    assert captured["model_config"] == {
        "model": "test-model",
        "google_api_key": "test-api-key",
    }

    assert "Never invent statistics" in captured["prompt"]


def test_build_review_agent_without_api_key(monkeypatch):
    monkeypatch.setattr(
        agent_module,
        "settings",
        SimpleNamespace(
            llm_api_key=None,
            llm_model="test-model",
        ),
    )

    with pytest.raises(
        ValueError,
        match="The LLM API key is not configured.",
    ):
        agent_module.build_review_agent(
            "5117c1a1-f1c2-46cd-b556-94e311d980c3"
        )