from utils.emotion_detection import analyze_journal_text


def test_emotion_classifier_outputs_valid_structure():
    samples = [
        ("I feel so grateful, happy, and proud of finishing my project today!", "Joy"),
        ("I feel lonely, heartbroken, and keep crying in my quiet room.", "Sadness"),
        ("I am furious and outraged that my work was unfairly dismissed.", "Anger"),
        ("My hands are shaking and I feel terrified about tomorrow's interview.", "Fear"),
        ("I organized my desk, checked my schedule, and bought groceries.", "Neutral"),
    ]

    for text, expected in samples:
        result = analyze_journal_text(text)
        assert result["predicted_emotion"] == expected
        assert 0.0 < result["confidence"] <= 1.0
        assert set(result["probabilities"].keys()) == {"Joy", "Sadness", "Anger", "Fear", "Neutral"}
        assert "not a clinical assessment" in result["explanation"].lower()
