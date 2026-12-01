# MindCare AI – AI-Powered Mental Wellness Monitoring and Support Platform

MindCare AI is a full-stack mental wellness monitoring, self-reflection, and emotional awareness web application built with **Python, Flask, SQLite, Scikit-learn, Bootstrap 5, and Chart.js**.

> **Disclaimer:** MindCare AI is a personal mental wellness and self-reflection tool. It is **not** a medical diagnostic system, does **not** prescribe medication, and does **not** replace licensed mental health professionals. In an emergency in India, call **112** or **Tele-MANAS at 14416**.

---

## Problem Statement

Students and working adults frequently experience daily academic, workplace, and personal stress without recognizing subtle patterns in their moods, sleep, or emotional triggers. Many avoid tracking their mental well-being because existing tools are cluttered, lack privacy assurances, or fail to connect daily reflections with actionable self-care habits.

## Objectives

1. Provide a calm, accessible, privacy-focused web platform for daily mood check-ins and reflective journaling.
2. Build an end-to-end NLP and Machine Learning pipeline (TF-IDF + Logistic Regression) to classify journal emotions (`Joy`, `Sadness`, `Anger`, `Fear`, `Neutral`) with transparent, non-clinical explanations.
3. Offer a safety-aware AI wellness chatbot that shares breathing exercises, relaxation tips, and daily routines while detecting possible crisis expressions and surfacing Indian emergency helplines (`112`, `14416`).
4. Deliver personalized wellness recommendations and Chart.js analytics across daily, weekly, and monthly timelines.
5. Enforce strong security practices including password hashing, CSRF protection, ORM query isolation, and full user account/data deletion.

---

## Key Features

- **User Authentication & Privacy Controls**: Registration, login/logout, Werkzeug password hashing, Flask-Login sessions, Flask-WTF CSRF protection, and permanent account/data deletion.
- **Interactive Dashboard**: Personalized greeting, today's mood summary, quick mood and journal entry forms, weekly emotional trend chart, recent activity feed, and top recommendations.
- **Daily Mood Tracker**: 8 mood categories (`Happy`, `Calm`, `Sad`, `Stressed`, `Angry`, `Anxious`, `Tired`, `Neutral`), intensity scale (1–5), custom date/time, personal notes, and edit/delete support.
- **AI-Powered Reflective Journal**: Text preprocessing, tokenization, TF-IDF vectorization, ML emotion prediction with confidence percentage, per-emotion probability breakdown, and sentiment polarity.
- **AI Wellness Chatbot & Crisis Safety Support**: Empathetic wellness guidance, breathing exercises (4-7-8, Box Breathing), grounding prompts, explicit AI boundary reminders, and multi-layered crisis risk detection displaying India Emergency (**112**) and Tele-MANAS (**14416**).
- **Personalized Recommendations Engine**: Tailored suggestions across Breathing, Meditation, Physical Activity, Journaling, Sleep Hygiene, Relaxation, and Daily Routine with transparent explanations.
- **Mood Analytics & Reports**: Interactive Chart.js visualizations with date-range filtering (`7d`, `30d`, `all`, or custom dates).

---

## Technology Stack

- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js
- **Backend**: Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Werkzeug
- **Database**: SQLite (`database/mindcare.db`)
- **AI / ML / NLP**: Scikit-learn (`TfidfVectorizer`, `LogisticRegression`), Pandas, NumPy, NLTK, Joblib
- **Testing & Deployment**: Pytest, Gunicorn, Render-ready (`Procfile`, `render.yaml`)

---

## System Architecture

```text
Browser (Bootstrap 5 + Chart.js + JS)
        │  HTTPS / CSRF-Protected Forms & JSON API
        ▼
Flask Web Application (app.py)
  ├── Auth & Security (Flask-Login, Werkzeug, Flask-WTF)
  ├── SQLAlchemy ORM (models.py) ──► SQLite (database/mindcare.db)
  ├── NLP Emotion Engine (utils/emotion_detection.py)
  │       └── Saved Artifacts (ml_model/emotion_model.pkl, vectorizer.pkl)
  ├── Wellness Chatbot & Safety (utils/safety_support.py)
  └── Recommendation Engine (utils/recommendations.py)
```

---

## Project Structure

```text
MindCare_AI/
├── app.py
├── config.py
├── models.py
├── requirements.txt
├── pytest.ini
├── Procfile
├── render.yaml
├── .env.example
├── .gitignore
├── README.md
├── database/
│   └── mindcare.db              # Auto-created locally (gitignored)
├── ml_model/
│   ├── sample_emotion_dataset.csv
│   ├── train_model.py
│   ├── emotion_model.pkl
│   ├── vectorizer.pkl
│   └── model_metadata.json
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── register.html
│   ├── login.html
│   ├── dashboard.html
│   ├── mood_tracker.html
│   ├── journal.html
│   ├── chatbot.html
│   ├── recommendations.html
│   ├── reports.html
│   ├── profile.html
│   └── error.html
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   ├── js/dashboard.js
│   └── images/mindcare-logo.svg
├── utils/
│   ├── emotion_detection.py
│   ├── recommendations.py
│   └── safety_support.py
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_mood.py
    ├── test_journal.py
    ├── test_emotion.py
    └── test_chatbot_safety.py
```

---

## Installation & Running Locally (Windows PowerShell)

1. **Create and activate a virtual environment**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Configure environment variables**
   ```powershell
   Copy-Item .env.example .env
   ```
   Update `SECRET_KEY` in `.env` with a strong random string.
4. **Train the NLP emotion model (already pre-generated, re-run anytime)**
   ```powershell
   python ml_model/train_model.py
   ```
5. **Run the Flask application**
   ```powershell
   python app.py
   ```
6. Open your browser to `http://127.0.0.1:5000`.

---

## AI / ML Emotion Model Details

- **Training Script**: `ml_model/train_model.py` (completely decoupled from Flask runtime).
- **Dataset**: `ml_model/sample_emotion_dataset.csv` — a clearly labeled 275-sentence development dataset balanced across 5 emotion categories (`Joy`, `Sadness`, `Anger`, `Fear`, `Neutral`).
- **Pipeline**: Text cleaning & normalization (preserving negations like `not`, `never`) → tokenization → `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` → `LogisticRegression(class_weight="balanced")` → exported via `joblib`.
- **Observed Development Split Metrics**: On an 80/20 stratified split (220 training / 55 test samples), the model achieved **69.09% development-split accuracy**. This is a development benchmark only and is **not** clinically validated.

---

## Database Schema (SQLAlchemy + SQLite)

1. `users`: Account profile, hashed password, wellness preferences, daily goal.
2. `mood_entries`: Daily mood category, intensity (1–5), timestamp, optional note (`user_id` FK).
3. `journal_entries`: Private journal title, text, timestamps (`user_id` FK).
4. `emotion_results`: Predicted emotion, confidence, sentiment polarity, probabilities JSON, explanation (`journal_id` & `user_id` FKs).
5. `recommendations`: Personalized wellness suggestions, reasoning, completion flag (`user_id` FK).
6. `chat_history`: User and chatbot messages with `is_crisis_flagged` indicator (`user_id` FK).

---

## Testing

Run the automated test suite covering authentication, user data isolation, mood CRUD, journal + ML integration, emotion classification, and chatbot safety checks:

```powershell
pytest -v
```

---

## Screenshots

*(Add screenshots of your running Landing Page, Dashboard, Mood Tracker, AI Journal Analysis, Wellness Chatbot, and Analytics Reports here before final project submission.)*

---

## Future Enhancements

- Optional transformer-based emotion fine-tuning (e.g., DistilBERT) on larger public emotion corpora.
- Multilingual journaling support for regional Indian languages.
- Exportable PDF wellness summaries for personal reflection or sharing with a counselor.

---

## Ethical & Medical Disclaimer

MindCare AI is built strictly for educational and personal wellness self-reflection purposes. It does not diagnose medical or psychiatric conditions, recommend medication, or provide emergency clinical intervention.
