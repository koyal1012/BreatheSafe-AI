"""
services/routine_service.py — AI Daily Routine Generator
=========================================================
Generates a personalized, AQI-aware daily routine using Gemini.
"""

import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL
from models.routine import save_routine, get_latest_routine, get_routines_for_session

_gemini_configured = False


def _ensure_gemini():
    global _gemini_configured
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_gemini_api_key_here":
        return False
    if not _gemini_configured:
        genai.configure(api_key=GEMINI_API_KEY)
        _gemini_configured = True
    return True


def generate_routine(session_id: str, city: str, aqi_data: dict,
                     family: dict) -> dict:
    """
    Generates an AQI-aware daily routine for the user's family.

    Args:
        session_id (str): Browser session ID.
        city       (str): City name.
        aqi_data   (dict): AQI info from aqi_service (aqi, category, pm25, etc.)
        family     (dict): {
            children: int, adults: int, elderly: int,
            has_respiratory: bool
        }

    Returns:
        dict: { success, routine_text, aqi_value, aqi_category, city }
    """
    aqi_value    = aqi_data.get("aqi", 150)
    aqi_category = aqi_data.get("category", "Unhealthy")
    pm25         = aqi_data.get("pm25", "N/A")

    children   = family.get("children", 0)
    adults     = family.get("adults", 1)
    elderly    = family.get("elderly", 0)
    resp_flag  = family.get("has_respiratory", False)

    sensitivity_note = ""
    if resp_flag:
        sensitivity_note = " One or more family members have respiratory sensitivity."

    prompt = f"""Create a detailed, time-blocked daily routine for a family living in {city}.

Current Air Quality:
- AQI: {aqi_value} ({aqi_category})
- PM2.5: {pm25} µg/m³
- Air Quality Description: {aqi_data.get('description', '')}

Family Composition:
- Children (under 12): {children}
- Adults (13–59): {adults}  
- Elderly (60+): {elderly}{sensitivity_note}

Requirements:
1. Create a time-blocked schedule from 5:00 AM to 10:00 PM
2. Recommend safer outdoor windows (if any) based on the AQI level
3. Suggest indoor alternatives for each activity
4. Include specific precautions for children and elderly if present
5. Add low-emission lifestyle tips specific to the AQI level
6. Use clear time blocks: "HH:MM AM/PM — Activity — Tip"
7. Include a brief health alert summary at the top
8. Keep the tone friendly, practical, and actionable

Format the routine with clear sections:
🚨 TODAY'S AIR QUALITY ALERT
📅 DAILY SCHEDULE
💡 KEY PRECAUTIONS
🌿 LOW-EMISSION TIPS"""

    if not _ensure_gemini():
        routine_text = _demo_routine(city, aqi_value, aqi_category,
                                     children, adults, elderly, resp_flag)
        try:
            save_routine(session_id, city, aqi_value, aqi_category, routine_text)
        except Exception:
            pass
        return {
            "success": True,
            "live": False,
            "demo": True,
            "demo_notice": "DEMO ROUTINE — Configure GEMINI_API_KEY for personalized AI routines.",
            "routine_text": routine_text,
            "aqi_value": aqi_value,
            "aqi_category": aqi_category,
            "city": city
        }

    try:
        model = genai.GenerativeModel(GEMINI_MODEL)
        response = model.generate_content(
            prompt,
            request_options={"timeout": 30}
        )
        routine_text = response.text.strip()
    except Exception as e:
        routine_text = _demo_routine(city, aqi_value, aqi_category,
                                     children, adults, elderly, resp_flag)
        return {
            "success": False,
            "live": False,
            "demo": True,
            "demo_notice": "Fallback schedule shown because Gemini AI could not be reached.",
            "error": f"Gemini error: {str(e)}",
            "routine_text": routine_text,
            "aqi_value": aqi_value,
            "aqi_category": aqi_category,
            "city": city
        }

    # Save to database
    try:
        save_routine(session_id, city, aqi_value, aqi_category, routine_text)
    except Exception:
        pass

    return {
        "success": True,
        "live": True,
        "routine_text": routine_text,
        "aqi_value": aqi_value,
        "aqi_category": aqi_category,
        "city": city
    }


def get_saved_routine(session_id: str) -> dict | None:
    """Returns the most recently saved routine for the session."""
    return get_latest_routine(session_id)


def get_routine_history(session_id: str, limit: int = 5) -> list:
    """Returns routine history for the session."""
    return get_routines_for_session(session_id, limit=limit)


def _demo_routine(city, aqi, category, children, adults, elderly, resp) -> str:
    """Returns a static demo routine when Gemini is unavailable."""
    alert_level = "⚠️ MODERATE CONCERN" if aqi < 150 else "🚨 HIGH ALERT"
    return f"""🚨 TODAY'S AIR QUALITY ALERT — {city}
AQI: {aqi} ({category}) | {alert_level}
{'Respiratory-sensitive members present — extra caution required.' if resp else ''}

📅 DAILY SCHEDULE (Demo — configure GEMINI_API_KEY for personalized routines)

5:00 AM  — Wake up. Keep windows closed. Check today's AQI reading.
6:00 AM  — Morning exercise INDOORS only (yoga, stretching). Avoid outdoor jogging.
7:00 AM  — Breakfast. Run kitchen exhaust fan while cooking.
8:00 AM  — School/work preparation. Wear N95 mask if going outdoors.
{'8:30 AM — Walk children to school via shortest route. Use masks.' if children > 0 else ''}
9:00 AM  — Best window for quick outdoor errands (before peak traffic pollution).
10:00 AM — Return indoors. Wash hands and face after outdoor exposure.
12:00 PM — Lunch. Keep windows closed during afternoon smog peak hours.
1:00 PM  — Avoid outdoor activities 12–4 PM (highest pollution period).
3:00 PM  — Indoor ventilation: Open windows briefly if AQI drops below 100.
{'4:00 PM — Elderly family members: Light indoor exercises only.' if elderly > 0 else ''}
5:00 PM  — Evening errands if AQI permits. Wear mask outdoors.
6:00 PM  — Dinner preparation. Use exhaust fan. Avoid deep frying (adds to indoor PM2.5).
7:00 PM  — Family indoor activities: reading, board games.
8:00 PM  — Check tomorrow's forecast. Adjust next day's plans.
10:00 PM — Sleep with windows closed or with air purifier running.

💡 KEY PRECAUTIONS
• N95/N99 masks for all outdoor trips when AQI > 150
{'• Children and elderly: Limit outdoor time to under 15 minutes' if (children + elderly) > 0 else ''}
{'• Respiratory-sensitive members: Stay indoors on high-AQI days' if resp else ''}
• Keep indoor plants (Spider Plant, Peace Lily) to help filter air
• Use HEPA air purifier in bedrooms during night

🌿 LOW-EMISSION TIPS
• Avoid burning garbage, leaves, or plastic
• Use public transport or carpool to reduce vehicle emissions
• Avoid using diesel generators unless essential
• Cook with LPG/induction instead of solid fuels
• Reduce cooking smoke with covered pots and exhaust fans

⚠️ DEMO DATA — This is a sample routine. Configure GEMINI_API_KEY in your .env file for a personalized AI-generated schedule."""
