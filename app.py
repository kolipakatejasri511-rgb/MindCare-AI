"""
MindCare AI – AI-Powered Mental Wellness Monitoring and Support Platform.

Main Flask application entry point with user authentication, mood tracking,
AI/NLP journal emotion analysis, wellness chatbot with safety support,
personalized recommendations, analytics, and privacy controls.
"""

from datetime import datetime, timedelta
import json
import os
import re
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from flask_wtf.csrf import CSRFError, CSRFProtect

from config import Config
from models import (
    ChatHistory,
    EmotionResult,
    JournalEntry,
    MoodEntry,
    Recommendation,
    User,
    db,
    utc_now,
)
from utils.emotion_detection import analyze_journal_text
from utils.recommendations import generate_personalized_recommendations
from utils.safety_support import INDIAN_CRISIS_RESOURCES, generate_wellness_response

MOOD_OPTIONS = [
    {"name": "Happy", "emoji": "😊", "color": "#2e9e6b"},
    {"name": "Calm", "emoji": "😌", "color": "#4ea8de"},
    {"name": "Sad", "emoji": "😢", "color": "#6c757d"},
    {"name": "Stressed", "emoji": "😫", "color": "#e07a5f"},
    {"name": "Angry", "emoji": "😠", "color": "#d9534f"},
    {"name": "Anxious", "emoji": "😰", "color": "#8e7cc3"},
    {"name": "Tired", "emoji": "😴", "color": "#7b8fa1"},
    {"name": "Neutral", "emoji": "😐", "color": "#64748b"},
]
VALID_MOOD_NAMES = {m["name"] for m in MOOD_OPTIONS}
MOOD_EMOJI_MAP = {m["name"]: m["emoji"] for m in MOOD_OPTIONS}

PREFERENCE_CHOICES = [
    ("breathing", "Breathing Exercises"),
    ("meditation", "Meditation & Mindfulness"),
    ("physical", "Physical Activity & Stretching"),
    ("journaling", "Reflective Journaling"),
    ("sleep", "Sleep Hygiene"),
    ("relaxation", "Relaxation & Breaks"),
    ("routine", "Healthy Daily Routine"),
]

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _is_safe_redirect_url(target: str | None) -> bool:
    """Allow only relative redirects within the same host."""
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/")


def _parse_datetime_input(raw_value: str | None) -> datetime:
    """Parse HTML datetime-local string or return current UTC naive datetime."""
    if not raw_value:
        return utc_now()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw_value.strip(), fmt)
        except ValueError:
            continue
    return utc_now()


def create_app(config_class=Config) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(app.config["DATABASE_DIR"], exist_ok=True)

    db.init_app(app)
    csrf = CSRFProtect(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "login"
    login_manager.login_message = "Please sign in to access your private MindCare AI dashboard."
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    with app.app_context():
        db.create_all()

    @app.context_processor
    def inject_globals():
        return {
            "mood_options": MOOD_OPTIONS,
            "mood_emoji_map": MOOD_EMOJI_MAP,
            "preference_choices": PREFERENCE_CHOICES,
            "indian_crisis_resources": INDIAN_CRISIS_RESOURCES,
        }

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Security token missing or expired. Please refresh and try again."}), 400
        flash("Your form session expired. Please submit again.", "warning")
        return redirect(request.referrer or url_for("index"))

    @app.errorhandler(404)
    def handle_404(_err):
        return render_template("error.html", code=404, message="The requested page could not be found."), 404

    @app.errorhandler(403)
    def handle_403(_err):
        return render_template("error.html", code=403, message="You do not have permission to access this resource."), 403

    @app.errorhandler(500)
    def handle_500(_err):
        return render_template("error.html", code=500, message="Something went wrong on our end. Please try again."), 500

    # ------------------------------------------------------------------
    # Public & Authentication Routes
    # ------------------------------------------------------------------

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            full_name = (request.form.get("full_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            confirm_password = request.form.get("confirm_password") or ""
            selected_prefs = request.form.getlist("preferences")

            if len(full_name) < 2 or len(full_name) > 100:
                flash("Please enter your full name (2 to 100 characters).", "danger")
                return render_template("register.html"), 400

            if not EMAIL_REGEX.match(email):
                flash("Please enter a valid email address.", "danger")
                return render_template("register.html"), 400

            if len(password) < 8:
                flash("Password must be at least 8 characters long.", "danger")
                return render_template("register.html"), 400

            if password != confirm_password:
                flash("Passwords do not match.", "danger")
                return render_template("register.html"), 400

            if User.query.filter_by(email=email).first():
                flash("An account with this email already exists. Please log in.", "warning")
                return render_template("register.html"), 400

            user = User(
                full_name=full_name,
                email=email,
                preferred_activities=",".join(selected_prefs) if selected_prefs else "breathing,meditation,journaling,physical,sleep",
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            flash("Registration successful! Please sign in to start tracking your wellness.", "success")
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            remember = bool(request.form.get("remember"))

            user = User.query.filter_by(email=email).first()
            if not user or not user.check_password(password):
                flash("Invalid email or password. Please check your details.", "danger")
                return render_template("login.html"), 401

            login_user(user, remember=remember)
            flash(f"Welcome back, {user.full_name}!", "success")

            next_page = request.args.get("next")
            if _is_safe_redirect_url(next_page):
                return redirect(next_page)
            return redirect(url_for("dashboard"))

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        flash("You have been safely signed out.", "info")
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # Dashboard
    # ------------------------------------------------------------------

    @app.route("/dashboard")
    @login_required
    def dashboard():
        now = utc_now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=6)

        all_moods = (
            MoodEntry.query.filter_by(user_id=current_user.id)
            .order_by(MoodEntry.recorded_at.desc())
            .all()
        )
        today_mood = next((m for m in all_moods if m.recorded_at >= today_start), None)
        recent_journals = (
            JournalEntry.query.filter_by(user_id=current_user.id)
            .order_by(JournalEntry.created_at.desc())
            .limit(4)
            .all()
        )
        recent_emotions = (
            EmotionResult.query.filter_by(user_id=current_user.id)
            .order_by(EmotionResult.analyzed_at.desc())
            .limit(5)
            .all()
        )

        # Ensure user has active recommendations synced to latest mood/preferences
        stored_recs = (
            Recommendation.query.filter_by(user_id=current_user.id)
            .order_by(Recommendation.created_at.desc())
            .limit(3)
            .all()
        )
        if not stored_recs:
            generated = generate_personalized_recommendations(current_user, all_moods, recent_emotions)
            for item in generated:
                db.session.add(
                    Recommendation(
                        user_id=current_user.id,
                        category=item["category"],
                        title=item["title"],
                        description=item["description"],
                        reason=item["reason"],
                        duration_minutes=item["duration_minutes"],
                    )
                )
            db.session.commit()
            stored_recs = (
                Recommendation.query.filter_by(user_id=current_user.id)
                .order_by(Recommendation.created_at.desc())
                .limit(3)
                .all()
            )

        # Weekly Chart.js data
        weekly_labels = []
        weekly_intensities = []
        for i in range(6, -1, -1):
            day = today_start - timedelta(days=i)
            next_day = day + timedelta(days=1)
            day_moods = [m.intensity for m in all_moods if day <= m.recorded_at < next_day]
            weekly_labels.append(day.strftime("%a %d"))
            weekly_intensities.append(round(sum(day_moods) / len(day_moods), 2) if day_moods else None)

        # Recent activity feed
        activities = []
        for m in all_moods[:4]:
            activities.append({
                "type": "Mood Check-In",
                "title": f"{MOOD_EMOJI_MAP.get(m.mood, '')} {m.mood} (Intensity {m.intensity}/5)",
                "timestamp": m.recorded_at,
                "url": url_for("mood_tracker"),
            })
        for j in recent_journals[:4]:
            emotion_label = j.emotion_result.predicted_emotion if j.emotion_result else "Analyzed"
            activities.append({
                "type": "Journal Entry",
                "title": f"{j.title} ({emotion_label})",
                "timestamp": j.created_at,
                "url": url_for("journal"),
            })
        recent_chats = (
            ChatHistory.query.filter_by(user_id=current_user.id, sender="user")
            .order_by(ChatHistory.created_at.desc())
            .limit(2)
            .all()
        )
        for c in recent_chats:
            activities.append({
                "type": "Wellness Chat",
                "title": "Visited AI Wellness Companion",
                "timestamp": c.created_at,
                "url": url_for("chatbot"),
            })
        activities.sort(key=lambda a: a["timestamp"], reverse=True)

        return render_template(
            "dashboard.html",
            today_mood=today_mood,
            total_moods=len(all_moods),
            total_journals=JournalEntry.query.filter_by(user_id=current_user.id).count(),
            recent_journals=recent_journals,
            recommendations=stored_recs,
            recent_activities=activities[:6],
            weekly_chart_data=json.dumps({
                "labels": weekly_labels,
                "intensities": weekly_intensities,
            }),
            default_datetime=now.strftime("%Y-%m-%dT%H:%M"),
        )

    # ------------------------------------------------------------------
    # Daily Mood Tracking
    # ------------------------------------------------------------------

    @app.route("/mood-tracker")
    @login_required
    def mood_tracker():
        moods = (
            MoodEntry.query.filter_by(user_id=current_user.id)
            .order_by(MoodEntry.recorded_at.desc())
            .all()
        )
        return render_template(
            "mood_tracker.html",
            moods=moods,
            default_datetime=utc_now().strftime("%Y-%m-%dT%H:%M"),
        )

    @app.route("/mood/add", methods=["POST"])
    @login_required
    def add_mood():
        mood = (request.form.get("mood") or "").strip()
        note = (request.form.get("note") or "").strip()
        recorded_at = _parse_datetime_input(request.form.get("recorded_at"))
        redirect_target = request.form.get("next")

        try:
            intensity = int(request.form.get("intensity", 3))
        except (TypeError, ValueError):
            intensity = 0

        if mood not in VALID_MOOD_NAMES:
            flash("Please choose a valid mood category.", "danger")
            return redirect(url_for("mood_tracker")), 400

        if intensity < 1 or intensity > 5:
            flash("Mood intensity must be between 1 and 5.", "danger")
            return redirect(url_for("mood_tracker")), 400

        entry = MoodEntry(
            user_id=current_user.id,
            mood=mood,
            intensity=intensity,
            note=note[:1000] if note else None,
            recorded_at=recorded_at,
        )
        db.session.add(entry)
        db.session.commit()

        flash(f"Mood '{mood}' (intensity {intensity}/5) saved successfully!", "success")
        if _is_safe_redirect_url(redirect_target):
            return redirect(redirect_target)
        return redirect(url_for("mood_tracker"))

    @app.route("/mood/edit/<int:mood_id>", methods=["POST"])
    @login_required
    def edit_mood(mood_id: int):
        entry = db.session.get(MoodEntry, mood_id)
        if not entry or entry.user_id != current_user.id:
            abort(403 if entry else 404)

        mood = (request.form.get("mood") or "").strip()
        note = (request.form.get("note") or "").strip()
        recorded_at = _parse_datetime_input(request.form.get("recorded_at"))

        try:
            intensity = int(request.form.get("intensity", entry.intensity))
        except (TypeError, ValueError):
            intensity = 0

        if mood not in VALID_MOOD_NAMES or intensity < 1 or intensity > 5:
            flash("Invalid mood or intensity value.", "danger")
            return redirect(url_for("mood_tracker")), 400

        entry.mood = mood
        entry.intensity = intensity
        entry.note = note[:1000] if note else None
        entry.recorded_at = recorded_at
        db.session.commit()

        flash("Mood entry updated.", "success")
        return redirect(url_for("mood_tracker"))

    @app.route("/mood/delete/<int:mood_id>", methods=["POST"])
    @login_required
    def delete_mood(mood_id: int):
        entry = db.session.get(MoodEntry, mood_id)
        if not entry or entry.user_id != current_user.id:
            abort(403 if entry else 404)

        db.session.delete(entry)
        db.session.commit()
        flash("Mood entry deleted.", "info")
        return redirect(url_for("mood_tracker"))

    # ------------------------------------------------------------------
    # AI-Powered Journal Analysis
    # ------------------------------------------------------------------

    @app.route("/journal")
    @login_required
    def journal():
        entries = (
            JournalEntry.query.filter_by(user_id=current_user.id)
            .order_by(JournalEntry.created_at.desc())
            .all()
        )
        return render_template("journal.html", entries=entries)

    @app.route("/journal/add", methods=["POST"])
    @login_required
    def add_journal():
        title = (request.form.get("title") or "").strip()
        content = (request.form.get("content") or "").strip()
        redirect_target = request.form.get("next")

        if not title or len(title) > 150:
            flash("Please provide a journal title (1 to 150 characters).", "danger")
            return redirect(url_for("journal")), 400

        if len(content) < 5:
            flash("Please write at least a short sentence in your journal entry.", "danger")
            return redirect(url_for("journal")), 400

        entry = JournalEntry(
            user_id=current_user.id,
            title=title,
            content=content,
        )
        db.session.add(entry)
        db.session.flush()

        analysis = analyze_journal_text(content)
        emotion_result = EmotionResult(
            user_id=current_user.id,
            journal_id=entry.id,
            predicted_emotion=analysis["predicted_emotion"],
            confidence=analysis["confidence"],
            sentiment_polarity=analysis["sentiment_polarity"],
            explanation=analysis["explanation"],
            probabilities_json=json.dumps(analysis["probabilities"]),
        )
        db.session.add(emotion_result)
        db.session.commit()

        flash(
            f"Journal saved and analyzed: detected '{analysis['predicted_emotion']}' "
            f"({analysis['confidence'] * 100:.1f}% confidence).",
            "success",
        )
        if _is_safe_redirect_url(redirect_target):
            return redirect(redirect_target)
        return redirect(url_for("journal"))

    @app.route("/journal/edit/<int:journal_id>", methods=["POST"])
    @login_required
    def edit_journal(journal_id: int):
        entry = db.session.get(JournalEntry, journal_id)
        if not entry or entry.user_id != current_user.id:
            abort(403 if entry else 404)

        title = (request.form.get("title") or "").strip()
        content = (request.form.get("content") or "").strip()

        if not title or len(title) > 150 or len(content) < 5:
            flash("Please provide a valid title and journal reflection.", "danger")
            return redirect(url_for("journal")), 400

        entry.title = title
        entry.content = content
        entry.updated_at = utc_now()

        analysis = analyze_journal_text(content)
        if entry.emotion_result:
            entry.emotion_result.predicted_emotion = analysis["predicted_emotion"]
            entry.emotion_result.confidence = analysis["confidence"]
            entry.emotion_result.sentiment_polarity = analysis["sentiment_polarity"]
            entry.emotion_result.explanation = analysis["explanation"]
            entry.emotion_result.probabilities_json = json.dumps(analysis["probabilities"])
            entry.emotion_result.analyzed_at = utc_now()
        else:
            db.session.add(
                EmotionResult(
                    user_id=current_user.id,
                    journal_id=entry.id,
                    predicted_emotion=analysis["predicted_emotion"],
                    confidence=analysis["confidence"],
                    sentiment_polarity=analysis["sentiment_polarity"],
                    explanation=analysis["explanation"],
                    probabilities_json=json.dumps(analysis["probabilities"]),
                )
            )

        db.session.commit()
        flash("Journal entry updated and re-analyzed.", "success")
        return redirect(url_for("journal"))

    @app.route("/journal/delete/<int:journal_id>", methods=["POST"])
    @login_required
    def delete_journal(journal_id: int):
        entry = db.session.get(JournalEntry, journal_id)
        if not entry or entry.user_id != current_user.id:
            abort(403 if entry else 404)

        db.session.delete(entry)
        db.session.commit()
        flash("Journal entry deleted.", "info")
        return redirect(url_for("journal"))

    # ------------------------------------------------------------------
    # AI Wellness Chatbot & Safety Support
    # ------------------------------------------------------------------

    def _process_chat_message(user_text: str) -> dict:
        recent_moods = (
            MoodEntry.query.filter_by(user_id=current_user.id)
            .order_by(MoodEntry.recorded_at.desc())
            .limit(5)
            .all()
        )
        try:
            emotion_info = analyze_journal_text(user_text)
        except Exception:
            emotion_info = None

        result = generate_wellness_response(
            user_message=user_text,
            emotion_info=emotion_info,
            recent_moods=recent_moods,
            user_name=current_user.full_name.split()[0],
        )

        user_row = ChatHistory(
            user_id=current_user.id,
            sender="user",
            message=user_text,
            is_crisis_flagged=result["is_crisis"],
        )
        bot_row = ChatHistory(
            user_id=current_user.id,
            sender="bot",
            message=result["reply"],
            is_crisis_flagged=result["is_crisis"],
        )
        db.session.add_all([user_row, bot_row])
        db.session.commit()
        return result

    @app.route("/chatbot", methods=["GET", "POST"])
    @login_required
    def chatbot():
        if request.method == "POST":
            message = (request.form.get("message") or "").strip()
            if not message:
                flash("Please type a message before sending.", "warning")
                return redirect(url_for("chatbot")), 400
            _process_chat_message(message[:1500])
            return redirect(url_for("chatbot"))

        messages = (
            ChatHistory.query.filter_by(user_id=current_user.id)
            .order_by(ChatHistory.created_at.asc())
            .all()
        )
        show_crisis_banner = any(m.is_crisis_flagged for m in messages[-4:])
        return render_template(
            "chatbot.html",
            messages=messages,
            show_crisis_banner=show_crisis_banner,
        )

    @app.route("/api/chatbot", methods=["POST"])
    @login_required
    def api_chatbot():
        payload = request.get_json(silent=True) or {}
        message = (payload.get("message") or "").strip()
        if not message:
            return jsonify({"error": "Message cannot be empty."}), 400

        result = _process_chat_message(message[:1500])
        return jsonify({
            "reply": result["reply"],
            "is_crisis": result["is_crisis"],
            "resources": result["crisis_details"].get("resources", []),
        })

    @app.route("/chatbot/clear", methods=["POST"])
    @login_required
    def clear_chatbot():
        ChatHistory.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        flash("Conversation history cleared.", "info")
        return redirect(url_for("chatbot"))

    # ------------------------------------------------------------------
    # Personalized Wellness Recommendations
    # ------------------------------------------------------------------

    @app.route("/recommendations")
    @login_required
    def recommendations():
        recs = (
            Recommendation.query.filter_by(user_id=current_user.id)
            .order_by(Recommendation.is_completed.asc(), Recommendation.created_at.desc())
            .all()
        )
        if not recs:
            recent_moods = (
                MoodEntry.query.filter_by(user_id=current_user.id)
                .order_by(MoodEntry.recorded_at.desc())
                .limit(7)
                .all()
            )
            recent_emotions = (
                EmotionResult.query.filter_by(user_id=current_user.id)
                .order_by(EmotionResult.analyzed_at.desc())
                .limit(5)
                .all()
            )
            for item in generate_personalized_recommendations(current_user, recent_moods, recent_emotions):
                db.session.add(
                    Recommendation(
                        user_id=current_user.id,
                        category=item["category"],
                        title=item["title"],
                        description=item["description"],
                        reason=item["reason"],
                        duration_minutes=item["duration_minutes"],
                    )
                )
            db.session.commit()
            recs = (
                Recommendation.query.filter_by(user_id=current_user.id)
                .order_by(Recommendation.is_completed.asc(), Recommendation.created_at.desc())
                .all()
            )
        return render_template("recommendations.html", recommendations=recs)

    @app.route("/recommendations/refresh", methods=["POST"])
    @login_required
    def refresh_recommendations():
        recent_moods = (
            MoodEntry.query.filter_by(user_id=current_user.id)
            .order_by(MoodEntry.recorded_at.desc())
            .limit(7)
            .all()
        )
        recent_emotions = (
            EmotionResult.query.filter_by(user_id=current_user.id)
            .order_by(EmotionResult.analyzed_at.desc())
            .limit(5)
            .all()
        )
        Recommendation.query.filter_by(user_id=current_user.id, is_completed=False).delete()
        existing_titles = {
            r.title for r in Recommendation.query.filter_by(user_id=current_user.id).all()
        }
        for item in generate_personalized_recommendations(current_user, recent_moods, recent_emotions):
            if item["title"] not in existing_titles:
                db.session.add(
                    Recommendation(
                        user_id=current_user.id,
                        category=item["category"],
                        title=item["title"],
                        description=item["description"],
                        reason=item["reason"],
                        duration_minutes=item["duration_minutes"],
                    )
                )
        db.session.commit()
        flash("Personalized wellness recommendations updated based on your recent activity.", "success")
        return redirect(url_for("recommendations"))

    @app.route("/recommendations/toggle/<int:rec_id>", methods=["POST"])
    @login_required
    def toggle_recommendation(rec_id: int):
        rec = db.session.get(Recommendation, rec_id)
        if not rec or rec.user_id != current_user.id:
            abort(403 if rec else 404)
        rec.is_completed = not rec.is_completed
        db.session.commit()
        return redirect(url_for("recommendations"))

    # ------------------------------------------------------------------
    # Analytics & Reports
    # ------------------------------------------------------------------

    def _build_analytics_payload(user_id: int, start_dt: datetime | None, end_dt: datetime | None) -> dict:
        mood_query = MoodEntry.query.filter_by(user_id=user_id)
        journal_query = JournalEntry.query.filter_by(user_id=user_id)

        if start_dt:
            mood_query = mood_query.filter(MoodEntry.recorded_at >= start_dt)
            journal_query = journal_query.filter(JournalEntry.created_at >= start_dt)
        if end_dt:
            mood_query = mood_query.filter(MoodEntry.recorded_at <= end_dt)
            journal_query = journal_query.filter(JournalEntry.created_at <= end_dt)

        moods = mood_query.order_by(MoodEntry.recorded_at.asc()).all()
        journals = journal_query.order_by(JournalEntry.created_at.asc()).all()

        # Daily average intensity
        daily_buckets: dict[str, list[int]] = {}
        mood_counts: dict[str, int] = {}
        for m in moods:
            day_key = m.recorded_at.strftime("%Y-%m-%d")
            daily_buckets.setdefault(day_key, []).append(m.intensity)
            mood_counts[m.mood] = mood_counts.get(m.mood, 0) + 1

        daily_labels = sorted(daily_buckets.keys())
        daily_avg = [round(sum(daily_buckets[d]) / len(daily_buckets[d]), 2) for d in daily_labels]

        # Weekly & Monthly summaries
        now = utc_now()
        last_7 = [m for m in moods if m.recorded_at >= now - timedelta(days=7)]
        last_30 = [m for m in moods if m.recorded_at >= now - timedelta(days=30)]

        # Emotion counts & trend
        emotion_counts = {"Joy": 0, "Sadness": 0, "Anger": 0, "Fear": 0, "Neutral": 0}
        journal_trend_labels = []
        journal_confidences = []
        journal_sentiments = []
        for j in journals:
            if j.emotion_result:
                em = j.emotion_result.predicted_emotion
                emotion_counts[em] = emotion_counts.get(em, 0) + 1
                journal_trend_labels.append(j.created_at.strftime("%b %d"))
                journal_confidences.append(round(j.emotion_result.confidence * 100, 1))
                journal_sentiments.append(j.emotion_result.sentiment_polarity or 0.0)

        return {
            "total_moods": len(moods),
            "avg_intensity": round(sum(m.intensity for m in moods) / len(moods), 2) if moods else 0,
            "weekly_count": len(last_7),
            "weekly_avg": round(sum(m.intensity for m in last_7) / len(last_7), 2) if last_7 else 0,
            "monthly_count": len(last_30),
            "monthly_avg": round(sum(m.intensity for m in last_30) / len(last_30), 2) if last_30 else 0,
            "total_journals": len(journals),
            "daily_labels": daily_labels,
            "daily_avg": daily_avg,
            "mood_labels": list(mood_counts.keys()),
            "mood_values": list(mood_counts.values()),
            "emotion_labels": list(emotion_counts.keys()),
            "emotion_values": list(emotion_counts.values()),
            "journal_trend_labels": journal_trend_labels,
            "journal_confidences": journal_confidences,
            "journal_sentiments": journal_sentiments,
            "moods_desc": list(reversed(moods)),
            "journals_desc": list(reversed(journals)),
        }

    @app.route("/reports")
    @login_required
    def reports():
        preset = request.args.get("range", "30d")
        start_str = request.args.get("start_date", "").strip()
        end_str = request.args.get("end_date", "").strip()

        now = utc_now()
        start_dt = None
        end_dt = None

        if start_str or end_str:
            preset = "custom"
            if start_str:
                try:
                    start_dt = datetime.strptime(start_str, "%Y-%m-%d")
                except ValueError:
                    start_dt = None
            if end_str:
                try:
                    end_dt = datetime.strptime(end_str, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
                except ValueError:
                    end_dt = None
        elif preset == "7d":
            start_dt = now - timedelta(days=7)
        elif preset == "30d":
            start_dt = now - timedelta(days=30)

        data = _build_analytics_payload(current_user.id, start_dt, end_dt)
        chart_json = json.dumps({
            "daily_labels": data["daily_labels"],
            "daily_avg": data["daily_avg"],
            "mood_labels": data["mood_labels"],
            "mood_values": data["mood_values"],
            "emotion_labels": data["emotion_labels"],
            "emotion_values": data["emotion_values"],
            "journal_trend_labels": data["journal_trend_labels"],
            "journal_sentiments": data["journal_sentiments"],
        })

        return render_template(
            "reports.html",
            analytics=data,
            chart_json=chart_json,
            preset=preset,
            start_date=start_str,
            end_date=end_str,
        )

    @app.route("/api/analytics")
    @login_required
    def api_analytics():
        days = request.args.get("days", default=30, type=int)
        start_dt = utc_now() - timedelta(days=max(1, min(days, 365)))
        data = _build_analytics_payload(current_user.id, start_dt, None)
        return jsonify({
            "total_moods": data["total_moods"],
            "avg_intensity": data["avg_intensity"],
            "total_journals": data["total_journals"],
            "daily_labels": data["daily_labels"],
            "daily_avg": data["daily_avg"],
            "mood_labels": data["mood_labels"],
            "mood_values": data["mood_values"],
            "emotion_labels": data["emotion_labels"],
            "emotion_values": data["emotion_values"],
        })

    # ------------------------------------------------------------------
    # Profile & Account Privacy Deletion
    # ------------------------------------------------------------------

    @app.route("/profile")
    @login_required
    def profile():
        return render_template(
            "profile.html",
            selected_prefs=set(current_user.get_preferences_list()),
            mood_count=MoodEntry.query.filter_by(user_id=current_user.id).count(),
            journal_count=JournalEntry.query.filter_by(user_id=current_user.id).count(),
            chat_count=ChatHistory.query.filter_by(user_id=current_user.id).count(),
        )

    @app.route("/profile/update", methods=["POST"])
    @login_required
    def update_profile():
        full_name = (request.form.get("full_name") or "").strip()
        daily_goal = (request.form.get("daily_goal") or "").strip()
        prefs = request.form.getlist("preferences")

        if len(full_name) < 2 or len(full_name) > 100:
            flash("Full name must be between 2 and 100 characters.", "danger")
            return redirect(url_for("profile")), 400

        current_user.full_name = full_name
        if daily_goal:
            current_user.daily_goal = daily_goal[:200]
        current_user.preferred_activities = ",".join(prefs) if prefs else "breathing,meditation"

        current_password = request.form.get("current_password") or ""
        new_password = request.form.get("new_password") or ""
        if new_password:
            if not current_user.check_password(current_password):
                flash("Current password is incorrect. Password was not changed.", "danger")
                return redirect(url_for("profile")), 400
            if len(new_password) < 8:
                flash("New password must be at least 8 characters long.", "danger")
                return redirect(url_for("profile")), 400
            current_user.set_password(new_password)

        db.session.commit()
        flash("Profile and wellness preferences updated successfully.", "success")
        return redirect(url_for("profile"))

    @app.route("/profile/delete-account", methods=["POST"])
    @login_required
    def delete_account():
        confirm_password = request.form.get("confirm_password") or ""
        if not current_user.check_password(confirm_password):
            flash("Incorrect password. Account deletion cancelled.", "danger")
            return redirect(url_for("profile")), 400

        user = db.session.get(User, current_user.id)
        logout_user()
        if user:
            db.session.delete(user)
            db.session.commit()

        flash("Your account and all private wellness records have been permanently deleted.", "info")
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "1") == "1"
    print(f"MindCare AI is running at: http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug_mode)
