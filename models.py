from datetime import datetime, timezone
import json
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utc_now() -> datetime:
    """Return naive UTC datetime compatible with SQLite storage and comparisons."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    """Registered MindCare AI user account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    preferred_activities = db.Column(
        db.String(255),
        nullable=False,
        default="breathing,meditation,journaling,physical,sleep",
    )
    daily_goal = db.Column(
        db.String(200),
        nullable=False,
        default="Check in with my mood daily and take 5 mindful minutes.",
    )
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    mood_entries = db.relationship(
        "MoodEntry", backref="user", lazy=True, cascade="all, delete-orphan"
    )
    journal_entries = db.relationship(
        "JournalEntry", backref="user", lazy=True, cascade="all, delete-orphan"
    )
    emotion_results = db.relationship(
        "EmotionResult", backref="user", lazy=True, cascade="all, delete-orphan"
    )
    recommendations = db.relationship(
        "Recommendation", backref="user", lazy=True, cascade="all, delete-orphan"
    )
    chat_history = db.relationship(
        "ChatHistory", backref="user", lazy=True, cascade="all, delete-orphan"
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def get_preferences_list(self) -> list[str]:
        return [p.strip() for p in (self.preferred_activities or "").split(",") if p.strip()]


class MoodEntry(db.Model):
    """Daily mood check-in recorded by a user."""

    __tablename__ = "mood_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    mood = db.Column(db.String(30), nullable=False)
    intensity = db.Column(db.Integer, nullable=False)
    note = db.Column(db.Text, nullable=True)
    recorded_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)


class JournalEntry(db.Model):
    """Private self-reflection journal entry."""

    __tablename__ = "journal_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    emotion_result = db.relationship(
        "EmotionResult",
        backref="journal_entry",
        uselist=False,
        cascade="all, delete-orphan",
    )


class EmotionResult(db.Model):
    """ML/NLP emotion analysis output linked to a journal entry."""

    __tablename__ = "emotion_results"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    journal_id = db.Column(
        db.Integer, db.ForeignKey("journal_entries.id"), nullable=False, unique=True
    )
    predicted_emotion = db.Column(db.String(30), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    sentiment_polarity = db.Column(db.Float, nullable=True)
    explanation = db.Column(db.Text, nullable=False)
    probabilities_json = db.Column(db.Text, nullable=True)
    analyzed_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def get_probabilities(self) -> dict[str, float]:
        if not self.probabilities_json:
            return {}
        try:
            return json.loads(self.probabilities_json)
        except json.JSONDecodeError:
            return {}


class Recommendation(db.Model):
    """Personalized wellness suggestion generated for a user."""

    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    duration_minutes = db.Column(db.Integer, default=5, nullable=False)
    is_completed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)


class ChatHistory(db.Model):
    """Wellness chatbot conversation message history."""

    __tablename__ = "chat_history"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    sender = db.Column(db.String(20), nullable=False)  # 'user' or 'bot'
    message = db.Column(db.Text, nullable=False)
    is_crisis_flagged = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)
