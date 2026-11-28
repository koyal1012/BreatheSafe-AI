"""
app.py — BreatheSafe AI Main Flask Application
===============================================
Entry point for the entire backend.
  - Serves the frontend HTML files
  - Registers all API route blueprints
  - Initializes the SQLite database on startup
"""

import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import SECRET_KEY, FLASK_DEBUG, validate_config
from database import init_db

# Resolve the frontend directory (one level up from backend/)
BACKEND_DIR  = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")


def create_app():
    """
    Application factory.
    Returns a fully configured Flask app instance.
    """
    app = Flask(__name__, static_folder=None)
    app.config["SECRET_KEY"] = SECRET_KEY
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

    # Ensure database tables are initialized automatically on app startup
    init_db()

    # ---------------------------------------------------------
    # CORS — allow requests from common local dev origins
    # ---------------------------------------------------------
    CORS(app, origins=[
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "null"
    ], supports_credentials=True)

    # ---------------------------------------------------------
    # Register Route Blueprints
    # ---------------------------------------------------------
    from routes.aqi_routes     import aqi_bp
    from routes.chat_routes    import chat_bp
    from routes.routine_routes import routine_bp
    from routes.indoor_routes  import indoor_bp
    from routes.user_routes    import user_bp

    app.register_blueprint(aqi_bp,     url_prefix="/api/aqi")
    app.register_blueprint(chat_bp,    url_prefix="/api/chat")
    app.register_blueprint(routine_bp, url_prefix="/api/routine")
    app.register_blueprint(indoor_bp,  url_prefix="/api/indoor")
    app.register_blueprint(user_bp,    url_prefix="/api/user")

    # ---------------------------------------------------------
    # Serve Frontend HTML Pages
    # ---------------------------------------------------------
    @app.route("/")
    @app.route("/index.html")
    def home():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/chatbot")
    @app.route("/chatbot.html")
    def chatbot():
        return send_from_directory(FRONTEND_DIR, "chatbot.html")

    @app.route("/routine")
    @app.route("/routine.html")
    def routine():
        return send_from_directory(FRONTEND_DIR, "routine.html")

    @app.route("/indoor-safety")
    @app.route("/indoor-safety.html")
    def indoor_safety():
        return send_from_directory(FRONTEND_DIR, "indoor-safety.html")

    # ---------------------------------------------------------
    # Serve Static CSS, JS, and Assets files
    # ---------------------------------------------------------
    @app.route("/css/<path:filename>")
    def serve_css(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, "css"), filename)

    @app.route("/js/<path:filename>")
    def serve_js(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, "js"), filename)

    @app.route("/assets/<path:filename>")
    def serve_assets(filename):
        return send_from_directory(os.path.join(FRONTEND_DIR, "assets"), filename)

    # ---------------------------------------------------------
    # Health Check
    # ---------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health_check():
        from config import GEMINI_API_KEY, WAQI_API_TOKEN
        return jsonify({
            "status": "ok",
            "message": "BreatheSafe AI backend is running!",
            "version": "1.0.0 - MVP (All Phases Complete)",
            "gemini_configured": bool(GEMINI_API_KEY and GEMINI_API_KEY not in ("your_gemini_api_key_here",)),
            "waqi_configured":   bool(WAQI_API_TOKEN  and WAQI_API_TOKEN  not in ("your_waqi_token_here", "demo")),
        })

    # ---------------------------------------------------------
    # Error Handlers
    # ---------------------------------------------------------
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found", "message": str(error)}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"error": "Server error", "message": str(error)}), 500

    return app


# =============================================================
# ENTRY POINT
# =============================================================
if __name__ == "__main__":
    print("\n" + "="*55)
    print("   BreatheSafe AI --- Backend Server")
    print("="*55)

    validate_config()
    init_db()

    app = create_app()

    print("[SERVER] Starting at: http://localhost:5000")
    print("[SERVER] Open in browser: http://localhost:5000")
    print("[SERVER] Health check:    http://localhost:5000/api/health")
    print("         Press CTRL+C to stop.\n")

    app.run(debug=FLASK_DEBUG, host="0.0.0.0", port=5000)
app = create_app()

if __name__ == "__main__":
    app.run(debug=FLASK_DEBUG)