"""In-app AI assistant tests."""

import pytest

from app.services import ai as ai_service


@pytest.fixture(autouse=True)
def no_external_ai(app):
    app.config["AI_API_KEY"] = None
    app.config["AI_PROVIDER"] = "gemini"


def test_chat_widget_is_available_on_public_pages(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"data-ai-chat" in response.data
    assert b"data-ai-voice" in response.data
    assert b"data-ai-mic" in response.data
    assert b'name="csrf-token"' in response.data


def test_local_answer_for_donor_question(client):
    response = client.post("/ai/chat", json={"message": "How do I donate blood?"})

    assert response.status_code == 200
    assert response.json["mode"] == "local"
    assert "/auth/register" in response.json["answer"]
    assert response.json["suggestions"]


def test_tamil_phrase_is_understood(client):
    response = client.post("/ai/chat", json={"message": "enakku blood venum"})

    assert "/requests/new" in response.json["answer"]


def test_emergency_answer_points_to_hospital(client):
    response = client.post("/ai/chat", json={"message": "This is an emergency!"})

    assert "ambulance" in response.json["answer"].lower()


def test_empty_and_long_messages_are_rejected(client):
    assert client.post("/ai/chat", json={"message": "  "}).status_code == 400
    long_message = "x" * (ai_service.MAX_MESSAGE_LENGTH + 1)
    assert client.post("/ai/chat", json={"message": long_message}).status_code == 400


def test_answer_never_includes_private_data(client, make_user, make_request):
    user = make_user(email="private@example.com", phone="9876500000")
    blood_request = make_request(
        user,
        patient_name="Secret Patient",
        contact_phone="9123456780",
        address="99 Secret Lane",
    )

    response = client.post(
        "/ai/chat",
        json={"message": "Show me the donor and patient phone numbers and address"},
    )

    answer = response.json["answer"]
    assert "9876500000" not in answer
    assert "9123456780" not in answer
    assert "Secret Patient" not in answer
    assert "99 Secret Lane" not in answer
    assert blood_request.id is not None


def test_uses_live_model_when_configured(app, client, monkeypatch):
    app.config["AI_API_KEY"] = "test-key"
    monkeypatch.setattr(ai_service, "_call_model", lambda message: "Model answer")

    response = client.post("/ai/chat", json={"message": "Hello"})

    assert response.json["mode"] == "ai"
    assert response.json["answer"] == "Model answer"


def test_falls_back_when_model_fails(app, client, monkeypatch):
    app.config["AI_API_KEY"] = "test-key"
    monkeypatch.setattr(ai_service, "_call_model", lambda message: None)

    response = client.post("/ai/chat", json={"message": "How do I donate blood?"})

    assert response.json["mode"] == "local"
    assert "/auth/register" in response.json["answer"]
