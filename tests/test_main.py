from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ask_rejects_empty_question():
    response = client.post("/api/ask", json={"question": "   "})
    assert response.status_code == 400


@patch("app.main.OpenAI")
def test_ask_returns_answer(mock_openai_cls, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    mock_client = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = "Offside is when an attacking player is nearer the goal line than the ball and second-last defender."
    mock_client.chat.completions.create.return_value.choices = [mock_choice]
    mock_openai_cls.return_value = mock_client

    response = client.post("/api/ask", json={"question": "What is offside?"})

    assert response.status_code == 200
    assert "offside" in response.json()["answer"].lower()
