"""
routes/aqi_routes.py — AQI API Routes
"""
from flask import Blueprint, request, jsonify
from services.aqi_service import fetch_aqi_for_city, get_city_history

aqi_bp = Blueprint("aqi", __name__)


@aqi_bp.route("/city", methods=["GET"])
def get_city_aqi():
    """GET /api/aqi/city?city=Delhi"""
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"success": False, "error": "city parameter is required."}), 400
    if len(city) > 100:
        return jsonify({"success": False, "error": "City name too long."}), 400
    result = fetch_aqi_for_city(city)

    weather = fetch_weather_for_city(city)
    result.update(weather)
    status = 200 if result.get("success") else 503
    return jsonify(result), status


@aqi_bp.route("/history", methods=["GET"])
def city_history():
    """GET /api/aqi/history?city=Delhi&limit=10"""
    city = request.args.get("city", "").strip()
    if not city:
        return jsonify({"success": False, "error": "city parameter is required."}), 400
    try:
        limit = min(int(request.args.get("limit", 10)), 50)
    except ValueError:
        limit = 10
    records = get_city_history(city, limit=limit)
    return jsonify({"success": True, "city": city, "history": records})
from services.weather_service import fetch_weather_for_city