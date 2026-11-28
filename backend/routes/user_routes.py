"""
routes/user_routes.py — User Profile API Routes
"""
from flask import Blueprint, request, jsonify, session
from models.user import create_user, get_user_by_session, update_user
from models.family_member import (
    add_family_member, get_members_by_user,
    get_member_summary, delete_family_member, delete_all_members_for_user
)
import uuid

user_bp = Blueprint("user", __name__)


def _get_session_id():
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


@user_bp.route("/profile", methods=["GET"])
def get_profile():
    """GET /api/user/profile?session_id=..."""
    session_id = request.args.get("session_id") or _get_session_id()
    user = get_user_by_session(session_id)
    if not user:
        # Create a default profile
        user = create_user(session_id, "Delhi")
    members = get_members_by_user(user["id"])
    summary = get_member_summary(user["id"])
    return jsonify({
        "success": True,
        "session_id": session_id,
        "profile": dict(user),
        "members": members,
        "summary": summary
    })


@user_bp.route("/profile", methods=["POST"])
def save_profile():
    """POST /api/user/profile  body: { city, children, adults, elderly, has_respiratory }"""
    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id") or _get_session_id()
    city = str(data.get("city", "Delhi")).strip()[:100]

    try:
        children  = max(0, int(data.get("children", 0)))
        adults    = max(0, int(data.get("adults", 1)))
        elderly   = max(0, int(data.get("elderly", 0)))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "children/adults/elderly must be numbers."}), 400

    has_respiratory = 1 if data.get("has_respiratory") else 0

    # Upsert user
    user = get_user_by_session(session_id)
    if not user:
        user = create_user(session_id, city)

    user = update_user(session_id, city=city,
                       num_children=children,
                       num_adults=adults,
                       num_elderly=elderly,
                       has_respiratory=has_respiratory)

    return jsonify({"success": True, "session_id": session_id, "profile": dict(user)})


@user_bp.route("/members", methods=["POST"])
def add_member():
    """POST /api/user/members  body: { session_id?, name, age_group, sensitivity }"""
    data = request.get_json(silent=True) or {}
    session_id  = data.get("session_id") or _get_session_id()
    name        = str(data.get("name", "Member")).strip()[:60] or "Member"
    age_group   = str(data.get("age_group", "adult")).strip()
    sensitivity = str(data.get("sensitivity", "normal")).strip()

    user = get_user_by_session(session_id)
    if not user:
        user = create_user(session_id, "Delhi")

    try:
        member = add_family_member(user["id"], name, age_group, sensitivity)
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 400

    members = get_members_by_user(user["id"])
    summary = get_member_summary(user["id"])
    return jsonify({
        "success": True,
        "member": member,
        "members": members,
        "summary": summary
    }), 201


@user_bp.route("/members/<int:member_id>", methods=["DELETE"])
def remove_member(member_id):
    """DELETE /api/user/members/<member_id>"""
    deleted = delete_family_member(member_id)
    if not deleted:
        return jsonify({"success": False, "error": "Member not found."}), 404
    return jsonify({"success": True, "deleted_id": member_id})


@user_bp.route("/session", methods=["GET"])
def new_session():
    """GET /api/user/session — creates or returns a session ID."""
    session_id = _get_session_id()
    return jsonify({"success": True, "session_id": session_id})
