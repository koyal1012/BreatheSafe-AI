"""
routes/indoor_routes.py — Indoor Safety & Alerts API Routes
"""
from flask import Blueprint, request, jsonify
from services.indoor_service import get_indoor_tips
from services.aqi_service import fetch_aqi_for_city

indoor_bp = Blueprint("indoor", __name__)


@indoor_bp.route("/tips", methods=["GET"])
def indoor_tips():
    """
    GET /api/indoor/tips?aqi=175&children=1&elderly=1&has_respiratory=true&ai=false
    Optional: ?city=Delhi (if aqi is omitted)
    """
    city = request.args.get("city", "").strip()
    aqi_param = request.args.get("aqi")
    aqi_info = None

    if aqi_param is not None and aqi_param != "":
        try:
            aqi_value = int(aqi_param)
            aqi_value = max(0, min(500, aqi_value))
        except (ValueError, TypeError):
            return jsonify({"success": False, "error": "aqi must be an integer 0–500."}), 400
    elif city:
        aqi_info = fetch_aqi_for_city(city)
        aqi_value = int(aqi_info.get("aqi", 150)) if aqi_info.get("success") else 150
    else:
        aqi_value = 150

    try:
        children = max(0, int(request.args.get("children", 0)))
        adults   = max(0, int(request.args.get("adults", 1)))
        elderly  = max(0, int(request.args.get("elderly", 0)))
    except ValueError:
        children, adults, elderly = 0, 1, 0

    has_respiratory = request.args.get("has_respiratory", "false").lower() == "true"
    include_ai      = request.args.get("ai", "false").lower() == "true"

    family = {
        "children": children,
        "adults": adults,
        "elderly": elderly,
        "has_respiratory": has_respiratory
    }

    result = get_indoor_tips(aqi_value, family, include_ai=include_ai)
    if aqi_info:
        result["city"] = aqi_info.get("city", city)
        result["live"] = aqi_info.get("live", False)
        result["demo"] = aqi_info.get("demo", False)
    return jsonify(result)


@indoor_bp.route("/alert", methods=["GET"])
def alert_level():
    """GET /api/indoor/alert?aqi=175 — returns alert level only."""
    try:
        aqi_value = max(0, min(500, int(request.args.get("aqi", 0))))
    except ValueError:
        return jsonify({"success": False, "error": "aqi must be an integer."}), 400

    result = get_indoor_tips(aqi_value)
    return jsonify({
        "success": True,
        "aqi": aqi_value,
        "alert": result["alert"],
        "category": result["category"],
        "color": result["color"]
    })
