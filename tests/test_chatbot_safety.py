from tests.conftest import extract_csrf_token, register_and_login
from utils.safety_support import assess_crisis_risk, generate_wellness_response


def test_layered_crisis_assessment_and_metaphor_handling():
    # Direct crisis phrase triggers safety support with Indian resources
    crisis_res = generate_wellness_response("I feel hopeless and I want to end my life tonight.")
    assert crisis_res["is_crisis"] is True
    assert "112" in crisis_res["reply"]
    assert "14416" in crisis_res["reply"]

    # Contextual distress without explicit suicide keyword still flags elevated risk
    contextual = assess_crisis_risk(
        "I feel completely hopeless, worthless, and like a burden, I cannot take this anymore tonight.",
        emotion_info={"predicted_emotion": "Sadness", "confidence": 0.8, "sentiment_polarity": -0.7},
    )
    assert contextual["is_crisis"] is True

    # Everyday idiom should NOT falsely trigger crisis alarm
    idiom = assess_crisis_risk("This math homework is killing me today, haha!")
    assert idiom["is_crisis"] is False


def test_medical_boundary_and_chatbot_api(client):
    register_and_login(client, "Chat Tester", "chat@example.com", "ChatPass123!")
    chat_page = client.get("/chatbot")
    assert chat_page.status_code == 200
    csrf = extract_csrf_token(chat_page.data)

    res = client.post(
        "/api/chatbot",
        json={"message": "Can you diagnose if I have clinical depression and prescribe medicine?"},
        headers={"X-CSRFToken": csrf},
    )
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["is_crisis"] is False
    assert "cannot diagnose" in payload["reply"].lower()
    assert "14416" in payload["reply"]
