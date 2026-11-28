"""
routes/chat_routes.py — Chatbot API Routes
"""
from flask import Blueprint, request, jsonify, session
from services.chat_service import chat, get_history, clear_history
import uuid

chat_bp = Blueprint("chat", __name__)


def _get_session_id():
    """Returns or creates a browser session ID."""
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


@chat_bp.route("/message", methods=["POST"])
def send_message():
    """POST /api/chat/message  body: { message, aqi_context? }"""
    data = request.get_json(silent=True) or {}
    user_message = str(data.get("message", "")).strip()
    aqi_context  = data.get("aqi_context", None)
    session_id   = data.get("session_id") or _get_session_id()

    if not user_message:
        return jsonify({"success": False, "error": "message field is required."}), 400
    if len(user_message) > 2000:
        return jsonify({"success": False, "error": "Message too long (max 2000 chars)."}), 400

    result = chat(session_id, user_message, aqi_context)
    result["session_id"] = session_id
    return jsonify(result)


@chat_bp.route("/history", methods=["GET"])
def chat_history():
    """GET /api/chat/history?session_id=...&limit=20"""
    session_id = request.args.get("session_id") or _get_session_id()
    try:
        limit = min(int(request.args.get("limit", 20)), 100)
    except ValueError:
        limit = 20
    messages = get_history(session_id, limit=limit)
    return jsonify({"success": True, "session_id": session_id, "messages": messages})


@chat_bp.route("/clear", methods=["POST"])
def clear_chat():
    """POST /api/chat/clear  body: { session_id? }"""
    data       = request.get_json(silent=True) or {}
    session_id = data.get("session_id") or _get_session_id()
    result     = clear_history(session_id)
    result["session_id"] = session_id
    return jsonify(result)
