"""
Personalized Wellness Recommendation Engine for MindCare AI.

Uses mood history, journal emotion results, and user-selected preferences
to suggest supportive self-care activities without making medical claims.
"""

RECOMMENDATION_CATALOG = [
    {
        "category": "Breathing",
        "pref_key": "breathing",
        "title": "4-7-8 Calming Breath Reset",
        "description": "Inhale through your nose for 4 seconds, hold gently for 7 seconds, and exhale slowly for 8 seconds for 4 cycles.",
        "duration_minutes": 5,
        "target_moods": {"Stressed", "Anxious", "Angry"},
        "target_emotions": {"Fear", "Anger"},
    },
    {
        "category": "Breathing",
        "pref_key": "breathing",
        "title": "Box Breathing for Focus",
        "description": "Practice equal 4-second counts: inhale 4s, hold 4s, exhale 4s, pause 4s to steady your rhythm.",
        "duration_minutes": 4,
        "target_moods": {"Stressed", "Anxious", "Neutral"},
        "target_emotions": {"Fear", "Neutral"},
    },
    {
        "category": "Meditation",
        "pref_key": "meditation",
        "title": "5-Minute Body Scan Mindfulness",
        "description": "Sit comfortably and gently notice tension from forehead to toes, relaxing each muscle group as you breathe out.",
        "duration_minutes": 5,
        "target_moods": {"Stressed", "Anxious", "Tired", "Sad"},
        "target_emotions": {"Fear", "Sadness", "Anger"},
    },
    {
        "category": "Meditation",
        "pref_key": "meditation",
        "title": "Gratitude & Grounding Reflection",
        "description": "Close your eyes for a few quiet minutes and mentally note three small moments or people you appreciate today.",
        "duration_minutes": 5,
        "target_moods": {"Happy", "Calm", "Neutral", "Sad"},
        "target_emotions": {"Joy", "Neutral", "Sadness"},
    },
    {
        "category": "Physical Activity",
        "pref_key": "physical",
        "title": "15-Minute Mindful Walk Outdoors",
        "description": "Take a brisk or gentle walk without checking notifications, paying attention to fresh air and steady movement.",
        "duration_minutes": 15,
        "target_moods": {"Sad", "Stressed", "Angry", "Neutral", "Happy"},
        "target_emotions": {"Sadness", "Anger", "Neutral", "Joy"},
    },
    {
        "category": "Physical Activity",
        "pref_key": "physical",
        "title": "Desk & Shoulder Mobility Stretch",
        "description": "Do slow neck rolls, shoulder shrugs, and gentle torso twists to release physical tightness built up during study or work.",
        "duration_minutes": 7,
        "target_moods": {"Stressed", "Tired", "Anxious"},
        "target_emotions": {"Fear", "Anger"},
    },
    {
        "category": "Journaling",
        "pref_key": "journaling",
        "title": "3-Line Brain Dump & Reframe",
        "description": "Write down what is weighing on your mind, underline one thing within your control today, and let the rest wait.",
        "duration_minutes": 8,
        "target_moods": {"Anxious", "Stressed", "Sad", "Angry"},
        "target_emotions": {"Fear", "Sadness", "Anger"},
    },
    {
        "category": "Journaling",
        "pref_key": "journaling",
        "title": "Daily Wins & Positive Anchor Log",
        "description": "Record two small accomplishments or moments of calm from today to build a balanced perspective over time.",
        "duration_minutes": 5,
        "target_moods": {"Happy", "Calm", "Neutral"},
        "target_emotions": {"Joy", "Neutral"},
    },
    {
        "category": "Sleep Hygiene",
        "pref_key": "sleep",
        "title": "Screen-Free 30-Minute Wind-Down",
        "description": "Dim room lights, silence non-urgent phone alerts, and read or listen to soft audio 30 minutes before sleep.",
        "duration_minutes": 30,
        "target_moods": {"Tired", "Anxious", "Stressed"},
        "target_emotions": {"Fear", "Sadness"},
    },
    {
        "category": "Relaxation",
        "pref_key": "relaxation",
        "title": "Warm Tea & Unplugged Break",
        "description": "Step away from screens for 10 minutes with water or herbal tea and simply rest your eyes.",
        "duration_minutes": 10,
        "target_moods": {"Tired", "Stressed", "Calm", "Angry"},
        "target_emotions": {"Anger", "Sadness", "Neutral"},
    },
    {
        "category": "Daily Routine",
        "pref_key": "routine",
        "title": "Morning Hydration & Sunlight Anchor",
        "description": "Drink a full glass of water and spend 5 minutes near natural daylight after waking up to support a steady daily rhythm.",
        "duration_minutes": 10,
        "target_moods": {"Tired", "Sad", "Neutral", "Calm", "Happy"},
        "target_emotions": {"Sadness", "Neutral", "Joy"},
    },
]


def generate_personalized_recommendations(user, recent_moods: list, recent_emotions: list) -> list[dict]:
    """
    Score and return personalized wellness recommendations with transparent non-medical explanations.
    """
    prefs = set(user.get_preferences_list()) if user else set()
    recent_mood_names = [m.mood for m in recent_moods[:7]]
    recent_emotion_names = [e.predicted_emotion for e in recent_emotions[:5]]
    dominant_mood = max(set(recent_mood_names), key=recent_mood_names.count) if recent_mood_names else None
    dominant_emotion = max(set(recent_emotion_names), key=recent_emotion_names.count) if recent_emotion_names else None

    scored = []
    for item in RECOMMENDATION_CATALOG:
        score = 1
        reasons = []

        if item["pref_key"] in prefs:
            score += 3
            reasons.append(f"matches your '{item['pref_key']}' preference")

        matched_moods = [m for m in recent_mood_names if m in item["target_moods"]]
        if matched_moods:
            score += 2 + (1 if dominant_mood in item["target_moods"] else 0)
            reasons.append(f"aligns with your recent '{matched_moods[0]}' mood check-in")

        matched_emotions = [e for e in recent_emotion_names if e in item["target_emotions"]]
        if matched_emotions:
            score += 2
            reasons.append(f"supports reflections showing '{matched_emotions[0]}'")

        if not reasons:
            reasons.append("supports balanced everyday mental wellness")

        reason_text = (
            f"Suggested because this {', and '.join(reasons)}. "
            "This is a general self-care tip, not medical advice."
        )

        scored.append((score, {
            "category": item["category"],
            "title": item["title"],
            "description": item["description"],
            "reason": reason_text,
            "duration_minutes": item["duration_minutes"],
        }))

    scored.sort(key=lambda pair: pair[0], reverse=True)

    # Ensure category diversity in top 6 recommendations
    selected = []
    seen_categories = set()
    for _, rec in scored:
        if rec["category"] not in seen_categories or len(selected) >= 5:
            selected.append(rec)
            seen_categories.add(rec["category"])
        if len(selected) == 6:
            break

    return selected
