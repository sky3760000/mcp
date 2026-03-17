"""Integration tests for the agent API (no live MCP / Ollama required)."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    from src.agent.api.app import app

    return TestClient(app)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_agent_returns_response(client):
    mock_ai_message = MagicMock()
    mock_ai_message.content = "Dishrin is the admin."
    mock_ai_message.tool_calls = []

    mock_result = {"messages": [mock_ai_message]}

    with patch("src.agent.api.routes.agent.graph") as mock_graph:
        mock_graph.invoke.return_value = mock_result
        response = client.post("/agent", json={"prompt": "Who is the admin?"})

    assert response.status_code == 200
    assert "Dishrin" in response.json()["response"]


def test_agent_empty_prompt(client):
    mock_ai_message = MagicMock()
    mock_ai_message.content = "No response generated."
    mock_ai_message.tool_calls = []

    with patch("src.agent.api.routes.agent.graph") as mock_graph:
        mock_graph.invoke.return_value = {"messages": [mock_ai_message]}
        response = client.post("/agent", json={"prompt": ""})

    assert response.status_code == 200
