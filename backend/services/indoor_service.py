"""
services/indoor_service.py — Indoor Safety Tips Service
=========================================================
Generates AI-powered indoor air quality recommendations based on AQI.
Also handles pollution alerts.
"""

import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL, get_aqi_category

_gemini_configured = False


def _ensure_gemini():
    global _gemini_configured
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        return False
    if not _gemini_configured:
        genai.configure(api_key=GEMINI_API_KEY)
        _gemini_configured = True
    return True


STATIC_TIPS = {
    "good": [
        {"icon": "🌱", "title": "Enjoy Fresh Air", "tip": "Open windows for natural ventilation. Great day to air out rooms."},
        {"icon": "🧹", "title": "Dust & Vacuum", "tip": "Good day for thorough cleaning — open windows while cleaning."},
        {"icon": "🌿", "title": "Indoor Plants", "tip": "Water your indoor plants. Peace Lily and Spider Plant are natural air purifiers."},
        {"icon": "😴", "title": "Sleep Comfortably", "tip": "Windows can stay slightly open overnight — air quality is safe."},
    ],
    "moderate": [
        {"icon": "🪟", "title": "Limited Ventilation", "tip": "Open windows briefly in the morning. Close during afternoon peak hours."},
        {"icon": "😷", "title": "Sensitive Groups", "tip": "Children and elderly should stay indoors. Use air purifier in living area."},
        {"icon": "🍳", "title": "Cooking Care", "tip": "Always use exhaust fan while cooking to prevent indoor PM2.5 buildup."},
        {"icon": "🌿", "title": "Indoor Plants", "tip": "Keep air-purifying plants: Spider Plant, Peace Lily, Aloe Vera."},
        {"icon": "🧽", "title": "Wet Mopping", "tip": "Wet mop floors instead of dry sweeping to avoid stirring up dust."},
    ],
    "sensitive": [
        {"icon": "🚪", "title": "Keep Windows Closed", "tip": "Keep windows and doors shut. Use weatherstripping to seal gaps."},
        {"icon": "💨", "title": "Air Purifier", "tip": "Run HEPA air purifier in main living areas. Change filters regularly."},
        {"icon": "😷", "title": "Indoor Masks", "tip": "Respiratory-sensitive members should wear masks even indoors on bad days."},
        {"icon": "🍳", "title": "No Deep Frying", "tip": "Avoid deep frying — it adds significant indoor PM2.5. Steam or boil instead."},
        {"icon": "🕯️", "title": "No Candles/Incense", "tip": "Avoid burning candles, incense, or agarbatti — they worsen indoor air."},
        {"icon": "🧹", "title": "Damp Cleaning Only", "tip": "Only damp-dust and wet mop. Never dry sweep or vacuum without HEPA filter."},
    ],
    "unhealthy": [
        {"icon": "🏠", "title": "Stay Indoors", "tip": "Everyone — especially children and elderly — should stay inside all day."},
        {"icon": "🔒", "title": "Seal Your Home", "tip": "Close all windows, doors, and vents. Use damp towels to seal door gaps."},
        {"icon": "💨", "title": "Air Purifier Essential", "tip": "HEPA air purifier must run continuously in occupied rooms."},
        {"icon": "😷", "title": "N95 Masks", "tip": "Wear N95 or N99 masks for any unavoidable outdoor trips."},
        {"icon": "🚿", "title": "Shower After Going Out", "tip": "Shower and change clothes immediately after outdoor exposure."},
        {"icon": "🌿", "title": "No Outdoor Plants", "tip": "Avoid working in garden or with outdoor plants today."},
        {"icon": "🏥", "title": "Watch for Symptoms", "tip": "Watch for coughing, eye irritation, or breathing difficulty. Seek medical help if severe."},
    ],
    "very_unhealthy": [
        {"icon": "🚨", "title": "HEALTH EMERGENCY", "tip": "Avoid all outdoor activity. This is an emergency air quality level."},
        {"icon": "🏠", "title": "Complete Lockdown", "tip": "No one — including healthy adults — should go outside unnecessarily."},
        {"icon": "💨", "title": "Maximum Purification", "tip": "Run all air purifiers on maximum. Keep all rooms sealed."},
        {"icon": "🏥", "title": "Medical Alert", "tip": "Anyone with asthma, COPD, or heart conditions should contact their doctor."},
        {"icon": "😷", "title": "Masks Even Indoors", "tip": "Respiratory-sensitive individuals should wear N95 masks even at home."},
        {"icon": "📱", "title": "Alert Neighbors", "tip": "Check on elderly or vulnerable neighbors — they may need help."},
    ],
    "hazardous": [
        {"icon": "☠️", "title": "HAZARDOUS — EMERGENCY", "tip": "Extreme health risk. All outdoor activity strictly prohibited."},
        {"icon": "🏠", "title": "Do Not Go Outside", "tip": "Stay indoors. If you must go out, wear N99/P100 respirator."},
        {"icon": "🏥", "title": "Seek Shelter", "tip": "Move to a building with air conditioning/HEPA filtration if your home is not sealed."},
        {"icon": "📞", "title": "Emergency Services", "tip": "Call emergency services if anyone shows severe respiratory distress."},
        {"icon": "🚰", "title": "Hydrate", "tip": "Drink plenty of water to help flush toxins. Avoid strenuous activities."},
    ]
}


def get_indoor_tips(aqi_value: int, family: dict = None, include_ai: bool = False) -> dict:
    """
    Returns indoor safety tips based on AQI level.
    Optionally includes AI-personalized recommendations via Gemini if requested
    and configured, falling back gracefully when unavailable.
    """
    family = family or {}
    category_info = get_aqi_category(aqi_value)
    category_key  = category_info["key"]
    tips = STATIC_TIPS.get(category_key, STATIC_TIPS["moderate"])

    alert = _build_alert(aqi_value, category_info, family)
    ai_advice = None
    ai_generated = False

    if include_ai and _ensure_gemini():
        try:
            children = family.get("children", 0)
            adults   = family.get("adults", 1)
            elderly  = family.get("elderly", 0)
            resp     = family.get("has_respiratory", False)
            prompt = (
                f"Give 4 concise, practical indoor air quality and winter smog safety "
                f"recommendations for a household with {children} child(ren), {adults} adult(s), "
                f"{elderly} elderly member(s), respiratory sensitivity: {'Yes' if resp else 'No'}, "
                f"when outdoor AQI is {aqi_value} ({category_info['label']}). "
                f"Include ventilation timing, indoor pollutant reduction (cooking/incense/dust), "
                f"and family protection. Keep under 160 words using bullet points."
            )
            model = genai.GenerativeModel(GEMINI_MODEL)
            response = model.generate_content(
                prompt,
                request_options={"timeout": 30}
            )
            ai_advice = response.text.strip()
            ai_generated = True
        except Exception:
            ai_advice = None
            ai_generated = False

    return {
        "success": True,
        "aqi": aqi_value,
        "category": category_info["label"],
        "category_key": category_key,
        "color": category_info["color"],
        "tips": tips,
        "alert": alert,
        "family_tips": _family_tips(aqi_value, family),
        "ai_advice": ai_advice,
        "ai_generated": ai_generated,
    }


def _build_alert(aqi: int, cat: dict, family: dict) -> dict:
    """Builds the alert banner info."""
    if aqi <= 50:
        return {"level": "none", "message": "Air quality is good. No special precautions needed.", "color": "#22c55e"}
    if aqi <= 100:
        return {"level": "low", "message": "Moderate air quality. Sensitive individuals should take precautions.", "color": "#eab308"}
    if aqi <= 150:
        return {"level": "medium", "message": "Unhealthy for sensitive groups. Limit children and elderly outdoor time.", "color": "#f97316"}
    if aqi <= 200:
        return {"level": "high", "message": "Unhealthy air quality. Avoid prolonged outdoor exposure. Use masks outdoors.", "color": "#ef4444"}
    if aqi <= 300:
        return {"level": "very_high", "message": "Very Unhealthy! Stay indoors. Health emergency for sensitive groups.", "color": "#a855f7"}
    return {"level": "emergency", "message": "HAZARDOUS AIR QUALITY. Do not go outside. Seal all windows and doors.", "color": "#7f1d1d"}


def _family_tips(aqi: int, family: dict) -> list:
    """Returns family-composition-specific tips."""
    tips = []
    children  = family.get("children", 0)
    elderly   = family.get("elderly", 0)
    resp      = family.get("has_respiratory", False)

    if children > 0 and aqi > 100:
        tips.append({"group": "Children", "icon": "👶", "tip": f"Keep children indoors. No outdoor play when AQI > 100. School commute: use N95 mask + shortest route."})
    if elderly > 0 and aqi > 100:
        tips.append({"group": "Elderly", "icon": "👴", "tip": f"Elderly members should stay indoors all day. Avoid climbing stairs if breathing feels difficult."})
    if resp and aqi > 50:
        tips.append({"group": "Respiratory Sensitive", "icon": "🫁", "tip": f"Keep rescue inhaler accessible. Avoid all outdoor activities. Run air purifier continuously."})
    if not tips:
        tips.append({"group": "All Members", "icon": "👨‍👩‍👧‍👦", "tip": "Follow general AQI guidelines. Monitor symptoms and check AQI regularly."})
    return tips
