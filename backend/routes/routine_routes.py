"""
routes/routine_routes.py — Daily Routine API Routes
"""
from flask import Blueprint, request, jsonify, session
from services.routine_service import generate_routine, get_saved_routine, get_routine_history
from services.aqi_service import fetch_aqi_for_city
from models.user import create_user, get_user_by_session, update_user
import uuid

routine_bp = Blueprint("routine", __name__)


def _get_session_id():
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


@routine_bp.route("/generate", methods=["POST"])
def generate():
    """
    POST /api/routine/generate
    Body: { city, children, adults, elderly, has_respiratory, session_id? }
    """
    data = request.get_json(silent=True) or {}
    city = str(data.get("city", "Delhi")).strip()[:100]
    session_id = data.get("session_id") or _get_session_id()

    try:
        children  = max(0, int(data.get("children", 0)))
        adults    = max(0, int(data.get("adults", 1)))
        elderly   = max(0, int(data.get("elderly", 0)))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "children/adults/elderly must be numbers."}), 400

    has_respiratory = bool(data.get("has_respiratory", False))

    if adults + children + elderly == 0:
        adults = 1  # Default to 1 adult

    # Persist user profile so chatbot and indoor safety share family context
    if not get_user_by_session(session_id):
        create_user(session_id, city)
    update_user(
        session_id,
        city=city,
        num_children=children,
        num_adults=adults,
        num_elderly=elderly,
        has_respiratory=1 if has_respiratory else 0
    )

    # Fetch live AQI for the city (or clearly label fallback/demo data)
    aqi_data = fetch_aqi_for_city(city)
    if not aqi_data.get("success"):
        aqi_data = {
            "success": True,
            "live": False,
            "demo": True,
            "demo_notice": "FALLBACK AQI — Live AQI unavailable for this city; using sample winter smog AQI (150).",
            "city": city,
            "aqi": 150,
            "category": "Unhealthy for Sensitive Groups",
            "description": "Live AQI unavailable; fallback baseline used.",
            "pm25": "N/A"
        }

    family = {
        "children": children,
        "adults": adults,
        "elderly": elderly,
        "has_respiratory": has_respiratory
    }

    result = generate_routine(session_id, city, aqi_data, family)
    result["session_id"] = session_id
    result["aqi_info"] = aqi_data
    return jsonify(result)


@routine_bp.route("/latest", methods=["GET"])
def latest_routine():
    """GET /api/routine/latest?session_id=..."""
    session_id = request.args.get("session_id") or _get_session_id()
    routine = get_saved_routine(session_id)
    if not routine:
        return jsonify({"success": False, "message": "No routine found for this session."}), 404
    return jsonify({"success": True, "routine": routine, "session_id": session_id})


@routine_bp.route("/history", methods=["GET"])
def routine_history():
    """GET /api/routine/history?session_id=...&limit=5"""
    session_id = request.args.get("session_id") or _get_session_id()
    try:
        limit = min(int(request.args.get("limit", 5)), 20)
    except ValueError:
        limit = 5
    history = get_routine_history(session_id, limit=limit)
    return jsonify({"success": True, "session_id": session_id, "history": history})
