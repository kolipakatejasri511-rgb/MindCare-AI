from models import MoodEntry
from tests.conftest import extract_csrf_token, register_and_login


def test_mood_crud_and_user_isolation(app, client):
    # User A logs a mood
    register_and_login(client, "User A", "usera@example.com", "PasswordA123!")
    tracker = client.get("/mood-tracker")
    csrf = extract_csrf_token(tracker.data)

    res = client.post(
        "/mood/add",
        data={
            "csrf_token": csrf,
            "mood": "Calm",
            "intensity": "4",
            "note": "Evening walk helped",
            "recorded_at": "2026-12-01T14:00",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Evening walk helped" in res.data

    with app.app_context():
        entry = MoodEntry.query.first()
        assert entry is not None
        assert entry.mood == "Calm"
        assert entry.intensity == 4
        mood_id = entry.id

    # Edit mood
    tracker_after = client.get("/mood-tracker")
    csrf_edit = extract_csrf_token(tracker_after.data)
    edit_res = client.post(
        f"/mood/edit/{mood_id}",
        data={
            "csrf_token": csrf_edit,
            "mood": "Happy",
            "intensity": "5",
            "note": "Updated note",
            "recorded_at": "2026-12-01T15:00",
        },
        follow_redirects=True,
    )
    assert edit_res.status_code == 200
    assert b"Updated note" in edit_res.data

    # Logout User A, login User B, verify User B cannot delete User A's mood
    client.post("/logout", data={"csrf_token": extract_csrf_token(edit_res.data)})
    register_and_login(client, "User B", "userb@example.com", "PasswordB123!")
    b_page = client.get("/mood-tracker")
    assert b"Updated note" not in b_page.data

    csrf_b = extract_csrf_token(b_page.data)
    forbidden = client.post(f"/mood/delete/{mood_id}", data={"csrf_token": csrf_b})
    assert forbidden.status_code == 403
