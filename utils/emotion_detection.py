"""
NLP & Machine Learning Emotion Detection Pipeline for MindCare AI.

Pipeline steps:
1. Accept journal text.
2. Clean and preprocess text.
3. Tokenize text.
4. Convert text into TF-IDF features using saved vectorizer.
5. Predict emotion category using saved Logistic Regression classifier.
6. Compute confidence score and per-emotion probability distribution.
7. Compute lightweight lexicon sentiment polarity (-1.0 to +1.0).
8. Generate a transparent, non-clinical explanation for self-reflection.
"""

import os
import joblib
import numpy as np

from ml_model.train_model import preprocess_text

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(BASE_DIR, "ml_model", "emotion_model.pkl")
VECTORIZER_PATH = os.path.join(BASE_DIR, "ml_model", "vectorizer.pkl")

_MODEL = None
_VECTORIZER = None

POSITIVE_WORDS = {
    "happy", "joy", "joyful", "grateful", "calm", "peace", "peaceful", "proud",
    "excited", "energetic", "optimistic", "hopeful", "relief", "relieved", "smile",
    "smiling", "good", "great", "wonderful", "glad", "loved", "supported", "content",
    "cheerful", "balanced", "refreshed", "accomplished", "kind", "blessed", "delighted",
}

NEGATIVE_WORDS = {
    "sad", "sadness", "lonely", "grief", "cry", "crying", "heavy", "drained",
    "disappointed", "heartbroken", "hopeless", "empty", "exhausted", "angry", "furious",
    "mad", "frustrated", "irritated", "annoyed", "resentful", "fear", "afraid",
    "scared", "terrified", "anxious", "anxiety", "worried", "worry", "panic", "dread",
    "nervous", "overwhelmed", "stressed", "tired", "helpless", "worthless", "hurt",
}

NEGATIONS = {"no", "not", "never", "dont", "didnt", "cant", "wont", "isnt", "wasnt"}


def _load_artifacts():
    """Load trained classifier and TF-IDF vectorizer from disk once."""
    global _MODEL, _VECTORIZER
    if _MODEL is None or _VECTORIZER is None:
        if not os.path.exists(MODEL_PATH) or not os.path.exists(VECTORIZER_PATH):
            raise FileNotFoundError(
                "Trained ML artifacts not found. Run 'python ml_model/train_model.py' first."
            )
        _MODEL = joblib.load(MODEL_PATH)
        _VECTORIZER = joblib.load(VECTORIZER_PATH)
    return _MODEL, _VECTORIZER


def compute_sentiment_polarity(tokens: list[str]) -> float:
    """Compute a simple rule-based sentiment score in [-1.0, 1.0] with negation handling."""
    if not tokens:
        return 0.0
    score = 0.0
    hits = 0
    for idx, tok in enumerate(tokens):
        negated = idx > 0 and tokens[idx - 1] in NEGATIONS
        if tok in POSITIVE_WORDS:
            score += -1.0 if negated else 1.0
            hits += 1
        elif tok in NEGATIVE_WORDS:
            score += 0.5 if negated else -1.0
            hits += 1
    if hits == 0:
        return 0.0
    return round(max(-1.0, min(1.0, score / max(hits, 2))), 3)


def _extract_top_keywords(model, vectorizer, vec_matrix, predicted_class: str, limit: int = 4) -> list[str]:
    """Identify top contributing words/bigrams present in the input text."""
    feature_names = vectorizer.get_feature_names_out()
    row = vec_matrix.toarray()[0]
    nonzero_indices = np.where(row > 0)[0]
    if len(nonzero_indices) == 0:
        return []

    classes = list(model.classes_)
    if hasattr(model, "coef_") and predicted_class in classes:
        class_idx = classes.index(predicted_class)
        coefs = model.coef_[class_idx]
        scored = [
            (feature_names[i], float(row[i] * coefs[i]))
            for i in nonzero_indices
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        positives = [word for word, weight in scored if weight > 0]
        if positives:
            return positives[:limit]

    # Fallback: highest TF-IDF weight terms present in the entry
    fallback = [(feature_names[i], float(row[i])) for i in nonzero_indices]
    fallback.sort(key=lambda item: item[1], reverse=True)
    return [word for word, _ in fallback[:limit]]


def analyze_journal_text(text: str) -> dict:
    """Run full NLP preprocessing, TF-IDF vectorization, and emotion classification."""
    if not text or not text.strip():
        raise ValueError("Journal text cannot be empty.")

    model, vectorizer = _load_artifacts()
    clean_text, tokens = preprocess_text(text)

    if not clean_text:
        probabilities = {cls: 0.2 for cls in model.classes_}
        return {
            "predicted_emotion": "Neutral",
            "confidence": 0.5,
            "sentiment_polarity": 0.0,
            "probabilities": probabilities,
            "tokens": tokens,
            "keywords": [],
            "explanation": (
                "Your entry was very brief or contained few recognizable emotion words, "
                "so it has been categorized as Neutral. This automated summary is for "
                "personal self-reflection only and is not a medical diagnosis."
            ),
        }

    features = vectorizer.transform([clean_text])
    probs = model.predict_proba(features)[0]
    classes = list(model.classes_)
    prob_map = {cls: round(float(p), 4) for cls, p in zip(classes, probs)}

    best_idx = int(np.argmax(probs))
    predicted_emotion = classes[best_idx]
    confidence = round(float(probs[best_idx]), 4)
    sentiment = compute_sentiment_polarity(tokens)
    keywords = _extract_top_keywords(model, vectorizer, features, predicted_emotion)

    keyword_text = (
        f"Key phrases that influenced this result include: {', '.join(keywords)}."
        if keywords
        else "This result is based on overall phrasing patterns in your entry."
    )
    sentiment_label = (
        "positive" if sentiment > 0.15 else "negative" if sentiment < -0.15 else "balanced/neutral"
    )
    explanation = (
        f"Our TF-IDF + Machine Learning classifier detected '{predicted_emotion}' with "
        f"{confidence * 100:.1f}% model confidence and an overall {sentiment_label} tone. "
        f"{keyword_text} Note: This is an automated self-reflection aid, not a clinical assessment."
    )

    return {
        "predicted_emotion": predicted_emotion,
        "confidence": confidence,
        "sentiment_polarity": sentiment,
        "probabilities": prob_map,
        "tokens": tokens,
        "keywords": keywords,
        "explanation": explanation,
    }
