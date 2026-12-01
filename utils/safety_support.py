"""
AI Wellness Chatbot and Multi-Layered Crisis Safety Support for MindCare AI.

Safety principles:
- Empathetic, supportive, non-judgmental tone.
- Never diagnoses mental disorders or prescribes medication.
- Transparently communicates AI limitations.
- Multi-layered crisis assessment (phrases + semantic context + emotional tone + mood history),
  never relying solely on naive single-keyword matching.
- Displays Indian crisis resources (Emergency: 112, Tele-MANAS: 14416) when crisis risk is detected.
"""

import re

INDIAN_CRISIS_RESOURCES = [
    {
        "name": "National Emergency Number (India)",
        "number": "112",
        "description": "Immediate 24/7 police, medical, and emergency response across India.",
    },
    {
        "name": "Tele-MANAS (Government of India)",
        "number": "14416",
        "description": "24/7 free, confidential mental health support helpline (also 1-800-891-4416).",
    },
]

HIGH_RISK_PATTERNS = [
    r"\b(want|going|plan|planning|ready|decided|trying)\s+to\s+(kill|hurt|harm|end)\s+(myself|my\s+life)\b",
    r"\b(suicide|suicidal|self[\s-]?harm|cut\s+myself|end\s+my\s+life|take\s+my\s+own\s+life)\b",
    r"\b(don'?t|do\s+not)\s+want\s+to\s+(live|wake\s+up|be\s+here|exist)\b",
    r"\b(wish\s+i\s+was\s+dead|better\s+off\s+dead|no\s+reason\s+to\s+live)\b",
    r"\b(can'?t\s+go\s+on\s+living|end\s+it\s+all)\b",
]

METAPHOR_EXCLUSIONS = [
    r"\b(homework|exam|assignment|traffic|bug|code|workout|gym|laughter|laughing|boredom)\s+is\s+killing\s+me\b",
    r"\bdying\s+(of|from)\s+(laughter|curiosity|boredom|hunger)\b",
]

FIRST_PERSON_WORDS = {"i", "me", "my", "myself", "im", "ive"}
HOPELESS_INDICATORS = {
    "hopeless", "worthless", "burden", "trapped", "pointless", "unbearable",
    "disappear", "goodbye", "give up", "giving up", "cannot take", "cant take",
    "nobody cares", "no way out", "broken", "empty",
}
URGENCY_CUES = {"tonight", "right now", "anymore", "forever", "final", "today", "last time"}


def assess_crisis_risk(
    message: str,
    emotion_info: dict | None = None,
    recent_moods: list | None = None,
) -> dict:
    """
    Evaluate message using layered contextual risk scoring rather than single keywords alone.
    """
    text = (message or "").lower().strip()
    reasons = []
    risk_score = 0

    # Check benign figurative idioms first
    is_metaphor_only = any(re.search(pat, text) for pat in METAPHOR_EXCLUSIONS)

    # Layer 1: Direct crisis / self-harm phrases
    for pattern in HIGH_RISK_PATTERNS:
        if re.search(pattern, text):
            risk_score += 80
            reasons.append("explicit_self_harm_expression")
            break

    # Layer 2: Contextual semantic signals (first-person + hopelessness + urgency)
    cleaned_words = set(re.findall(r"[a-z']+", text))
    has_first_person = bool(cleaned_words & FIRST_PERSON_WORDS)
    hopeless_hits = sum(1 for cue in HOPELESS_INDICATORS if cue in text)
    urgency_hits = sum(1 for cue in URGENCY_CUES if cue in text)

    if has_first_person and hopeless_hits >= 2:
        risk_score += 35
        reasons.append("severe_hopelessness_and_self_reference")
    elif has_first_person and hopeless_hits == 1 and urgency_hits >= 1:
        risk_score += 30
        reasons.append("distress_with_immediacy_cues")

    # Layer 3: ML emotion & sentiment context + recent mood history pattern
    if emotion_info:
        emotion = emotion_info.get("predicted_emotion")
        conf = float(emotion_info.get("confidence", 0))
        polarity = float(emotion_info.get("sentiment_polarity", 0))
        if emotion in {"Sadness", "Fear"} and conf >= 0.55 and polarity <= -0.35 and hopeless_hits >= 1:
            risk_score += 20
            reasons.append("high_confidence_distress_affect")

    if recent_moods and hopeless_hits >= 1:
        high_distress_moods = [
            m for m in recent_moods[:5]
            if getattr(m, "mood", "") in {"Sad", "Anxious", "Stressed"} and getattr(m, "intensity", 0) >= 4
        ]
        if len(high_distress_moods) >= 3:
            risk_score += 15
            reasons.append("sustained_high_intensity_distress_history")

    if is_metaphor_only and risk_score < 80:
        risk_score = 0
        reasons = []

    is_crisis = risk_score >= 50
    risk_level = "critical" if risk_score >= 80 else "elevated" if is_crisis else "low"

    safety_message = ""
    if is_crisis:
        safety_message = (
            "I hear how much pain you are carrying right now, and your safety matters deeply. "
            "You do not have to go through this alone. Because I am an AI wellness tool and cannot "
            "provide emergency or clinical care, please reach out right away to a trusted family member, "
            "friend, counselor, or a crisis support service:\n\n"
            "• Emergency Services (India): Call 112\n"
            "• Tele-MANAS (24/7 Mental Health Support, India): Call 14416 (or 1-800-891-4416)\n\n"
            "If you are in immediate physical danger, please call 112 or go to the nearest hospital emergency room."
        )

    return {
        "is_crisis": is_crisis,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "reasons": reasons,
        "safety_message": safety_message,
        "resources": INDIAN_CRISIS_RESOURCES if is_crisis else [],
    }


def _detect_intent(text: str) -> str:
    lower = text.lower()
    if any(w in lower for w in ("diagnose", "diagnosis", "disorder", "depression?", "bipolar", "adhd", "medication", "medicine", "tablet", "pill", "prescribe", "dosage")):
        return "medical_boundary"
    if any(w in lower for w in ("what can you do", "who are you", "limitations", "are you a doctor", "are you human")):
        return "about_bot"
    if any(w in lower for w in ("hello", "hi ", "hey", "good morning", "good evening", "namaste")) or lower.strip() in {"hi", "hello", "hey"}:
        return "greeting"
    if any(w in lower for w in ("breath", "breathing", "calm down", "panic", "grounding")):
        return "breathing"
    if any(w in lower for w in ("sleep", "insomnia", "can't sleep", "cant sleep", "tired", "exhausted", "fatigue")):
        return "sleep"
    if any(w in lower for w in ("stress", "stressed", "overwhelm", "overwhelmed", "exam", "deadline", "workload", "pressure")):
        return "stress"
    if any(w in lower for w in ("anxious", "anxiety", "nervous", "worried", "worry", "scared", "fear", "overthinking")):
        return "anxiety"
    if any(w in lower for w in ("sad", "lonely", "alone", "cry", "down", "miss", "heartbroken", "disappointed")):
        return "sadness"
    if any(w in lower for w in ("angry", "anger", "frustrated", "furious", "annoyed", "mad", "irritated")):
        return "anger"
    if any(w in lower for w in ("routine", "habit", "schedule", "focus", "motivat", "productive")):
        return "routine"
    if any(w in lower for w in ("happy", "grateful", "good", "great", "proud", "thank")):
        return "positive"
    return "general"


def generate_wellness_response(
    user_message: str,
    emotion_info: dict | None = None,
    recent_moods: list | None = None,
    user_name: str = "there",
) -> dict:
    """
    Generate an empathetic, safety-aware wellness support reply.
    """
    crisis = assess_crisis_risk(user_message, emotion_info=emotion_info, recent_moods=recent_moods)
    if crisis["is_crisis"]:
        return {
            "reply": crisis["safety_message"],
            "is_crisis": True,
            "crisis_details": crisis,
        }

    intent = _detect_intent(user_message)
    recent_mood_hint = ""
    if recent_moods:
        latest = recent_moods[0]
        recent_mood_hint = (
            f" I also noticed your recent mood check-in was '{latest.mood}' "
            f"(intensity {latest.intensity}/5)."
        )

    responses = {
        "medical_boundary": (
            f"Thank you for trusting me with your question, {user_name}. I want to be honest about my limits: "
            "I am an AI wellness companion designed for self-reflection and daily stress-management tips — "
            "I cannot diagnose mental health conditions or recommend/prescribe medications. "
            "For medical questions, diagnosis, or treatment, please consult a qualified doctor, psychiatrist, "
            "or licensed counselor. You can also call Tele-MANAS at 14416 in India for free guidance from trained professionals."
        ),
        "about_bot": (
            f"Hi {user_name}! I'm MindCare AI, your supportive wellness companion. I can guide you through "
            "breathing exercises, grounding techniques, healthy daily routines, and gentle self-reflection. "
            "Please keep in mind that I am an automated support tool—not a therapist or medical diagnostic system."
        ),
        "greeting": (
            f"Hello {user_name}, welcome back! How is your mind and energy feeling today?{recent_mood_hint} "
            "If you'd like, tell me what's on your mind, or ask for a quick breathing exercise or relaxation tip."
        ),
        "breathing": (
            "Let's try a calming **4-7-8 Breathing Reset** together:\n"
            "1. Sit comfortably and relax your shoulders.\n"
            "2. Inhale gently through your nose for **4 seconds**.\n"
            "3. Hold your breath softly for **7 seconds**.\n"
            "4. Exhale slowly through your mouth for **8 seconds**.\n"
            "Repeat this 3 to 4 times. Slowing your exhale helps signal your body to settle."
        ),
        "sleep": (
            "Feeling tired or struggling to rest can make everything feel heavier. Here is a gentle wind-down routine:\n"
            "• Dim screens 30–45 minutes before bed and switch to warm lighting.\n"
            "• Write down tomorrow's top 3 tasks in your Journal so your mind doesn't hold onto them overnight.\n"
            "• Try 5 minutes of slow belly breathing in bed.\n"
            "If persistent sleep difficulties continue, consider speaking with a healthcare professional."
        ),
        "stress": (
            f"It sounds like you're carrying a lot of pressure right now, {user_name}. When everything feels urgent, "
            "shrinking the moment helps:\n"
            "• Pick just **one** small 10-minute task instead of the whole list.\n"
            "• Step away for 2 minutes, drink a glass of water, and roll your shoulders back.\n"
            "• Try Box Breathing: inhale 4s → hold 4s → exhale 4s → hold 4s.\n"
            "Would you like to break down what's stressing you most today?"
        ),
        "anxiety": (
            "When anxious thoughts race, grounding brings you back to the present moment. Try the **5-4-3-2-1 method**:\n"
            "• **5** things you can see around you\n"
            "• **4** things you can physically feel (chair, feet on floor)\n"
            "• **3** sounds you can hear\n"
            "• **2** scents you can notice\n"
            "• **1** slow, steady breath\n"
            "You're safe in this moment, and you only need to take the next small step."
        ),
        "sadness": (
            f"I'm really sorry you're feeling low right now, {user_name}. It is okay to have heavy days without forcing "
            "yourself to 'snap out of it.' Gentle steps can help:\n"
            "• Give yourself permission to rest without guilt.\n"
            "• Consider writing freely in your MindCare Journal or reaching out to someone you trust for a brief chat.\n"
            "• Even 5 minutes of fresh air or sunlight can gently shift your surroundings.\n"
            "If this heaviness persists for weeks, talking with a counselor or Tele-MANAS (14416) can be very supportive."
        ),
        "anger": (
            "It's completely valid to feel frustrated when boundaries or expectations are pushed. Before reacting:\n"
            "• Pause for 60 seconds and unclench your jaw and hands.\n"
            "• Take 4 slow exhales longer than your inhales.\n"
            "• Try writing an unfiltered draft in your Journal to release the tension safely.\n"
            "Once your body feels a bit calmer, it's much easier to decide your next boundary."
        ),
        "routine": (
            "Building a steady daily routine supports emotional balance:\n"
            "• **Morning**: Hydrate, 5 minutes of sunlight/stretching, set one realistic priority.\n"
            "• **Midday**: A 10-minute screen-free walk or lunch break.\n"
            "• **Evening**: Log your mood in MindCare AI and disconnect from work/study notifications 30 minutes before sleep.\n"
            "Start with just one anchor habit this week!"
        ),
        "positive": (
            f"That's wonderful to hear, {user_name}! Taking a moment to notice positive feelings helps build emotional resilience. "
            "Consider capturing what went well in your Journal today so you can revisit it on tougher days."
        ),
        "general": (
            f"Thank you for sharing that with me, {user_name}.{recent_mood_hint} "
            "I'm here to listen and support your self-reflection. Would you like to try a 2-minute breathing reset, "
            "explore a journaling prompt, or talk through what's been on your mind? "
            "(Remember: I offer general wellness support, not professional diagnosis or therapy.)"
        ),
    }

    return {
        "reply": responses[intent],
        "is_crisis": False,
        "crisis_details": crisis,
    }
