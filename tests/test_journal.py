from models import EmotionResult, JournalEntry
from tests.conftest import extract_csrf_token, register_and_login


def test_journal_creation_ml_link_and_privacy(app, client):
    register_and_login(client, "Journal User", "journal@example.com", "JournalPass123!")
    page = client.get("/journal")
    csrf = extract_csrf_token(page.data)

    res = client.post(
        "/journal/add",
        data={
            "csrf_token": csrf,
            "title": "Project Milestone",
            "content": "I feel very happy and proud after solving my coding challenges today.",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Project Milestone" in res.data

    with app.app_context():
        entry = JournalEntry.query.first()
        assert entry is not None
        assert entry.emotion_result is not None
        assert entry.emotion_result.predicted_emotion in {"Joy", "Sadness", "Anger", "Fear", "Neutral"}
        assert 0.0 <= entry.emotion_result.confidence <= 1.0
        journal_id = entry.id

    # Verify reports & recommendations pages work cleanly
    reports_res = client.get("/reports?range=30d")
    assert reports_res.status_code == 200
    recs_res = client.get("/recommendations")
    assert recs_res.status_code == 200

    # Logout and verify another user gets 403 on edit
    logout_csrf = extract_csrf_token(recs_res.data)
    client.post("/logout", data={"csrf_token": logout_csrf})
    register_and_login(client, "Other User", "other@example.com", "OtherPass123!")
    other_page = client.get("/journal")
    assert b"Project Milestone" not in other_page.data

    res_forbidden = client.post(
        f"/journal/edit/{journal_id}",
        data={"csrf_token": extract_csrf_token(other_page.data), "title": "Hack", "content": "Attempted edit"},
    )
    assert res_forbidden.status_code == 403
