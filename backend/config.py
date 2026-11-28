"""
config.py — BreatheSafe AI Configuration
=========================================
This file is the central configuration hub for the entire application.

HOW IT WORKS:
  - It reads API keys and settings from the .env file (using python-dotenv).
  - Every other module imports from here, so you only need to change keys
    in one place (.env file).
  - It also defines the AQI category thresholds used across the whole app.

AQI SCALE (US Standard):
  0–50    → Good
  51–100  → Moderate
  101–150 → Unhealthy for Sensitive Groups
  151–200 → Unhealthy
  201–300 → Very Unhealthy
  301+    → Hazardous
"""

import os
from dotenv import load_dotenv

_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_BACKEND_DIR)

# Load all variables from the project root .env file into the environment.
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

# =============================================================
# API KEYS — Read from .env file
# =============================================================

# Your Google Gemini API key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Your WAQI (World Air Quality Index) API token
WAQI_API_TOKEN = os.getenv("WAQI_API_TOKEN")

# Flask secret key (used for session security)
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")

# =============================================================
# FLASK SETTINGS
# =============================================================

FLASK_ENV = os.getenv("FLASK_ENV", "development")
FLASK_DEBUG = (
    False
    if FLASK_ENV.lower() == "production"
    else os.getenv("FLASK_DEBUG", "True").lower() == "true"
)

# =============================================================
# DATABASE SETTINGS
# =============================================================

# Path to the SQLite database file (resolved relative to backend folder)
_raw_db_path = os.getenv("DATABASE_PATH", "../database/breathesafe.db")
DATABASE_PATH = (
    _raw_db_path
    if os.path.isabs(_raw_db_path)
    else os.path.normpath(os.path.join(_BACKEND_DIR, _raw_db_path))
)

# =============================================================
# GEMINI MODEL SETTINGS
# =============================================================

# Using gemini-flash-latest: verified live-supported Gemini Flash model alias.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")

# =============================================================
# WAQI API SETTINGS
# =============================================================

# Base URL for all WAQI API calls
WAQI_BASE_URL = "https://api.waqi.info"

# =============================================================
# AQI CATEGORY THRESHOLDS (US AQI Scale)
# =============================================================
# These are used by aqi_service.py and alert_service.py to categorize
# and color-code air quality data.

AQI_CATEGORIES = {
    "good": {
        "range": (0, 50),
        "label": "Good",
        "color": "#22c55e",        # Green
        "emoji": "😊",
        "description": "Air quality is satisfactory. Outdoor activities are safe."
    },
    "moderate": {
        "range": (51, 100),
        "label": "Moderate",
        "color": "#eab308",        # Yellow
        "emoji": "😐",
        "description": "Acceptable air quality. Sensitive individuals should limit prolonged outdoor exertion."
    },
    "sensitive": {
        "range": (101, 150),
        "label": "Unhealthy for Sensitive Groups",
        "color": "#f97316",        # Orange
        "emoji": "😷",
        "description": "Children, elderly and those with respiratory issues should reduce outdoor activity."
    },
    "unhealthy": {
        "range": (151, 200),
        "label": "Unhealthy",
        "color": "#ef4444",        # Red
        "emoji": "🚨",
        "description": "Everyone may experience health effects. Limit outdoor activities."
    },
    "very_unhealthy": {
        "range": (201, 300),
        "label": "Very Unhealthy",
        "color": "#a855f7",        # Purple
        "emoji": "⚠️",
        "description": "Health alert! Everyone should avoid prolonged outdoor exposure."
    },
    "hazardous": {
        "range": (301, 500),
        "label": "Hazardous",
        "color": "#7f1d1d",        # Dark Red/Maroon
        "emoji": "☠️",
        "description": "Emergency conditions. Stay indoors. Wear N95 masks if going out."
    }
}


def get_aqi_category(aqi_value: int) -> dict:
    """
    Returns the AQI category dictionary for a given AQI integer value.

    Example:
        get_aqi_category(175) → AQI_CATEGORIES["unhealthy"]

    Args:
        aqi_value (int): The raw AQI number (0–500)

    Returns:
        dict: A category dict with keys: range, label, color, emoji, description
    """
    for category, data in AQI_CATEGORIES.items():
        low, high = data["range"]
        if low <= aqi_value <= high:
            return {**data, "key": category}

    # If AQI exceeds 500 (rare edge case), return hazardous
    return {**AQI_CATEGORIES["hazardous"], "key": "hazardous"}


# =============================================================
# STARTUP VALIDATION
# =============================================================

def validate_config():
    """
    Checks that all required API keys are present.
    Called once when the Flask app starts.
    Prints a warning (not an error) if keys are missing so the app still loads.
    """
    missing = []

    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        missing.append("GEMINI_API_KEY")

    if not WAQI_API_TOKEN or WAQI_API_TOKEN == "your_waqi_token_here":
        missing.append("WAQI_API_TOKEN")

    if missing:
        print("\n" + "="*55)
        print("WARNING: Missing API keys in your .env file:")
        for key in missing:
            print(f"   -> {key} is not set")
        print("   Some features will not work until keys are added.")
        print("="*55 + "\n")
    else:
        print("[OK] Config loaded. All API keys present.")
