"""
Standalone ML/NLP training script for MindCare AI emotion classification.

Keeps model training completely separate from the Flask web application.
Uses a documented sample development emotion dataset (or a custom CSV passed via --data)
with five target classes: Joy, Sadness, Anger, Fear, Neutral.

Note: Evaluated strictly on the development split; not claimed as clinically validated.
"""

import argparse
import json
import os
import re
import string
import sys
from datetime import datetime, timezone

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

# Add parent directory to path so we share the exact preprocessing helper
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Meaningful stopwords excluding negations so phrases like "not happy" keep context
FALLBACK_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "for",
    "from", "has", "have", "had", "he", "her", "hers", "him", "his", "i",
    "if", "in", "into", "is", "it", "its", "me", "my", "of", "on", "or",
    "our", "ours", "she", "so", "than", "that", "the", "their", "theirs",
    "them", "then", "there", "these", "they", "this", "those", "to", "too",
    "us", "was", "we", "were", "what", "when", "where", "which", "who",
    "whom", "why", "will", "with", "you", "your", "yours",
}
NEGATION_WORDS = {"no", "not", "nor", "never", "dont", "didnt", "cant", "wont", "isnt", "wasnt"}


def _get_stopwords() -> set[str]:
    try:
        from nltk.corpus import stopwords
        words = set(stopwords.words("english")) - NEGATION_WORDS
        return words
    except LookupError:
        return FALLBACK_STOPWORDS


def preprocess_text(text: str) -> tuple[str, list[str]]:
    """
    Clean, normalize, and tokenize journal text.
    Returns (cleaned_text_for_vectorizer, filtered_tokens_list).
    """
    if not text:
        return "", []

    cleaned = text.lower()
    cleaned = re.sub(r"http\S+|www\S+", " ", cleaned)
    cleaned = re.sub(r"[^a-z\s']", " ", cleaned)
    cleaned = cleaned.replace("'", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    raw_tokens = [tok for tok in cleaned.split(" ") if tok and tok not in string.punctuation]
    stop_words = _get_stopwords()
    tokens = [tok for tok in raw_tokens if tok not in stop_words and len(tok) > 1]

    # Use stemmed/lemmatized fallback only if wordnet is locally available
    try:
        from nltk.stem import WordNetLemmatizer
        lemmatizer = WordNetLemmatizer()
        tokens = [lemmatizer.lemmatize(tok) for tok in tokens]
    except LookupError:
        pass

    return " ".join(tokens), tokens


def train_and_save(data_path: str, output_dir: str) -> dict:
    """Train TF-IDF + Logistic Regression emotion classifier and export artifacts."""
    df = pd.read_csv(data_path)
    df = df.dropna(subset=["text", "emotion"]).copy()
    df["emotion"] = df["emotion"].astype(str).str.strip()

    valid_emotions = {"Joy", "Sadness", "Anger", "Fear", "Neutral"}
    df = df[df["emotion"].isin(valid_emotions)].copy()

    if len(df) < 25:
        raise ValueError("Dataset must contain at least 25 labeled rows across emotion categories.")

    processed = df["text"].astype(str).apply(lambda t: preprocess_text(t)[0])
    df["clean_text"] = processed

    X_train, X_test, y_train, y_test = train_test_split(
        df["clean_text"],
        df["emotion"],
        test_size=0.2,
        random_state=42,
        stratify=df["emotion"],
    )

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
        min_df=1,
    )
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    classifier = LogisticRegression(
        max_iter=1000,
        C=5.0,
        class_weight="balanced",
        random_state=42,
    )
    classifier.fit(X_train_vec, y_train)

    y_pred = classifier.predict(X_test_vec)
    dev_accuracy = float(accuracy_score(y_test, y_pred))
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    report_text = classification_report(y_test, y_pred, zero_division=0)

    os.makedirs(output_dir, exist_ok=True)
    model_path = os.path.join(output_dir, "emotion_model.pkl")
    vec_path = os.path.join(output_dir, "vectorizer.pkl")
    meta_path = os.path.join(output_dir, "model_metadata.json")

    joblib.dump(classifier, model_path)
    joblib.dump(vectorizer, vec_path)

    metadata = {
        "model_type": "TF-IDF + LogisticRegression",
        "classes": list(classifier.classes_),
        "dataset_path": os.path.basename(data_path),
        "dataset_note": "Development sample emotion dataset (not clinically validated).",
        "total_samples": int(len(df)),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "dev_split_accuracy": round(dev_accuracy, 4),
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "classification_report": report,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    print("=== MindCare AI Emotion Classifier Training Complete ===")
    print(f"Dataset: {data_path} ({len(df)} samples)")
    print(f"Train/Test split: {len(X_train)} / {len(X_test)}")
    print(f"Development split accuracy: {dev_accuracy:.2%}")
    print("\nClassification Report (Development Split Only):\n")
    print(report_text)
    print(f"Saved model to: {model_path}")
    print(f"Saved vectorizer to: {vec_path}")
    return metadata


if __name__ == "__main__":
    default_dir = os.path.dirname(os.path.abspath(__file__))
    parser = argparse.ArgumentParser(description="Train MindCare AI emotion classifier.")
    parser.add_argument(
        "--data",
        default=os.path.join(default_dir, "sample_emotion_dataset.csv"),
        help="Path to CSV file with 'text' and 'emotion' columns.",
    )
    parser.add_argument(
        "--output",
        default=default_dir,
        help="Directory to save emotion_model.pkl and vectorizer.pkl.",
    )
    args = parser.parse_args()
    train_and_save(args.data, args.output)
