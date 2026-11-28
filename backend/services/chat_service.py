"""
services/chat_service.py — Gemini AI Chatbot Service
======================================================
Sends user messages to Gemini with air-quality context
and maintains conversation history in SQLite.
"""

import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from models.chat_history import (
    save_message, get_chat_history,
    get_recent_messages_for_gemini, delete_chat_history
)
from models.user import get_user_by_session

_gemini_configured = False


def _is_valid_gemini_key() -> bool:
    return bool(GEMINI_API_KEY and GEMINI_API_KEY != "your_gemini_api_key_here")


def _ensure_gemini():
    """Configure Gemini SDK once."""
    global _gemini_configured
    if not _is_valid_gemini_key():
        return False
    if not _gemini_configured:
        genai.configure(api_key=GEMINI_API_KEY)
        _gemini_configured = True
    return True


SYSTEM_PROMPT = """You are BreatheSafe AI, a friendly and knowledgeable urban air quality assistant.
You help families — including children, elderly members, and those with respiratory sensitivities — 
navigate severe winter smog and poor air quality conditions.

Your expertise includes:
- AQI (Air Quality Index) interpretation and health implications
- PM2.5, PM10, NO2, O3, CO — what they mean and their health effects
- Outdoor activity recommendations based on AQI levels
- Indoor air quality improvement strategies
- N95/N99 mask usage guidance
- Low-emission lifestyle routines
- Family safety recommendations tailored to age and health sensitivity
- Pollution alert interpretation

Guidelines:
- Always be empathetic, clear, and actionable
- Tailor advice to the user's family composition when mentioned
- If live AQI data is provided in the message, use it in your response
- Do not provide specific medical diagnoses — recommend consulting doctors for health concerns
- Keep responses concise but informative
- Use simple language that non-experts can understand
- Respond in the same language the user uses"""


def chat(session_id: str, user_message: str, aqi_context: dict = None) -> dict:
    """
    Sends a user message to Gemini and returns the AI response.

    Args:
        session_id   (str): Browser session ID for history tracking.
        user_message (str): The user's question or message.
        aqi_context  (dict): Optional current AQI data to inject into context.

    Returns:
        dict: { success, reply, session_id } or { success: False, error }
    """
    if not user_message or not user_message.strip():
        return {"success": False, "error": "Message cannot be empty."}

    if not _ensure_gemini():
        return {
            "success": False,
            "error": "Gemini API key not configured. Add GEMINI_API_KEY to your .env file.",
            "demo_reply": _demo_reply(user_message)
        }

    # Build context-enriched message
    context_parts = []
    if aqi_context and aqi_context.get("success"):
        data_label = "DEMO DATA" if aqi_context.get("demo") else "LIVE DATA"
        context_parts.append(
            f"[AQI Context ({data_label}) — {aqi_context.get('city', 'your city')}: "
            f"AQI {aqi_context.get('aqi', 'N/A')} ({aqi_context.get('category', 'N/A')}), "
            f"PM2.5: {aqi_context.get('pm25', 'N/A')} µg/m³, "
            f"PM10: {aqi_context.get('pm10', 'N/A')} µg/m³]"
        )

    profile = get_user_by_session(session_id)
    if profile:
        context_parts.append(
            f"[Family Profile — City: {profile.get('city', 'Delhi')}, "
            f"Children: {profile.get('num_children', 0)}, "
            f"Adults: {profile.get('num_adults', 1)}, "
            f"Elderly: {profile.get('num_elderly', 0)}, "
            f"Respiratory sensitivity: {'Yes' if profile.get('has_respiratory') else 'No'}]"
        )

    enriched_message = user_message.strip()
    if context_parts:
        enriched_message = "\n".join(context_parts) + "\n\nUser Question: " + user_message.strip()

    # Retrieve prior conversation history BEFORE saving the new user message
    prior_history = get_recent_messages_for_gemini(session_id, limit=8)

    # Save the user's message to database
    save_message(session_id, "user", user_message.strip())

    try:
        model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT
        )

        # Ensure strictly alternating user/model turns in history
        gemini_history = []
        expected_role = "user"
        for msg in prior_history:
            if msg["role"] == expected_role:
                gemini_history.append({
                    "role": msg["role"],
                    "parts": [msg["parts"]]
                })
                expected_role = "model" if expected_role == "user" else "user"
        if gemini_history and gemini_history[-1]["role"] == "user":
            gemini_history.pop()

        chat_session = model.start_chat(history=gemini_history)
        response = chat_session.send_message(
            enriched_message,
            request_options={"timeout": 30}
        )
        reply_text = response.text.strip()

    except Exception as e:
        error_str = str(e)
        return {
            "success": False,
            "error": f"Gemini API error: {error_str}",
            "demo_reply": _demo_reply(user_message, key_configured=True)
        }

    # Save the AI reply to database
    save_message(session_id, "assistant", reply_text)

    return {
        "success": True,
        "reply": reply_text,
        "session_id": session_id
    }


def get_history(session_id: str, limit: int = 30) -> list:
    """Returns chat history for a session."""
    return get_chat_history(session_id, limit=limit)


def clear_history(session_id: str) -> dict:
    """Clears all chat history for a session."""
    count = delete_chat_history(session_id)
    return {"success": True, "deleted": count}


def _demo_reply(user_message: str, key_configured: bool = False) -> str:
    """Returns a canned fallback reply when Gemini is unconfigured or temporarily unreachable."""
    notice = (
        "⚠️ Live Gemini AI temporarily unavailable — showing standard guidance."
        if key_configured
        else "⚠️ DEMO MODE — Configure GEMINI_API_KEY in .env for live AI responses."
    )
    lower = user_message.lower()
    if any(w in lower for w in ["pm2.5", "pm25", "particulate"]):
        return ("PM2.5 refers to fine particulate matter smaller than 2.5 micrometres. "
                "It penetrates deep into the lungs and bloodstream, making it the most "
                "dangerous air pollutant for health. WHO safe limit is 15 µg/m³ (annual mean). "
                + notice)
    if any(w in lower for w in ["aqi", "air quality", "pollution"]):
        return ("The Air Quality Index (AQI) is a standardised scale (0–500) measuring "
                "how polluted the air is. 0–50 = Good (green), 51–100 = Moderate, "
                "101–150 = Unhealthy for Sensitive Groups, 151–200 = Unhealthy (red), "
                "201–300 = Very Unhealthy, 301+ = Hazardous. "
                + notice)
    if any(w in lower for w in ["mask", "n95", "protection"]):
        return ("N95 masks filter 95% of airborne particles including PM2.5. "
                "They are recommended when AQI exceeds 150. Ensure a proper seal "
                "around the face. Children and elderly should stay indoors instead. "
                + notice)
    return ("Hello! I'm BreatheSafe AI. I can help with AQI interpretation, "
            "outdoor activity safety, indoor air quality tips, and family health recommendations. "
            + notice)
