"""
test_api.py — End-to-End API & Frontend Route Tests (Isolated DB)
==================================================================
Tests Flask HTML/static routes, API endpoints, validation, and database
persistence using an isolated temporary SQLite database.

Usage:
    cd backend
    python test_api.py
"""

import os
import sys
import tempfile

venv_site = os.path.join(os.path.dirname(__file__), "venv", "Lib", "site-packages")
if os.path.isdir(venv_site) and venv_site not in sys.path:
    sys.path.append(venv_site)

import config
import database

# Isolate tests from the production database
_temp_dir = tempfile.TemporaryDirectory()
_test_db_path = os.path.join(_temp_dir.name, "test_api_breathesafe.db")
config.DATABASE_PATH = _test_db_path
database.DATABASE_PATH = _test_db_path

from app import create_app

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []


def check(label, condition, detail=""):
    status = PASS if condition else FAIL
    msg = f"  {status} {label}"
    if detail:
        msg += f" | {detail}"
    print(msg)
    results.append((status, label))


def run_tests():
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    print("\n" + "=" * 60)
    print("  BreatheSafe AI — End-to-End Route & API Tests")
    print("=" * 60)

    # 1. Frontend HTML Pages & Static Assets
    print("\n[1] Frontend Pages & Static Assets")
    for route in ["/", "/index.html", "/chatbot", "/chatbot.html",
                  "/routine", "/routine.html", "/indoor-safety", "/indoor-safety.html"]:
        r = client.get(route)
        check(f"GET {route}", r.status_code == 200 and b"BreatheSafe AI" in r.data, f"HTTP {r.status_code}")

    for asset in ["/css/style.css", "/css/dashboard.css", "/css/chatbot.css",
                  "/js/main.js", "/js/dashboard.js", "/js/chatbot.js",
                  "/js/routine.js", "/js/alerts.js"]:
        r = client.get(asset)
        check(f"GET {asset}", r.status_code == 200 and len(r.data) > 50, f"HTTP {r.status_code}")

    # 2. Health Endpoint
    print("\n[2] Health & Error Handling")
    r = client.get("/api/health")
    data = r.get_json()
    check("GET /api/health -> 200", r.status_code == 200 and data["status"] == "ok")
    check("Health hides secret values", "AIza" not in str(data))

    r404 = client.get("/api/nonexistent-endpoint")
    check("404 returns JSON", r404.status_code == 404 and r404.is_json)

    # 3. AQI Endpoints
    print("\n[3] AQI Endpoints")
    r_bad = client.get("/api/aqi/city")
    check("GET /api/aqi/city missing city -> 400", r_bad.status_code == 400)

    r_aqi = client.get("/api/aqi/city?city=Delhi")
    aqi_json = r_aqi.get_json()
    check("GET /api/aqi/city?city=Delhi", r_aqi.status_code == 200 and aqi_json["success"] is True)
    check("Demo data explicitly labeled when WAQI unconfigured",
          aqi_json.get("live") is True or (aqi_json.get("demo") is True and "DEMO" in aqi_json.get("demo_notice", "")))

    r_hist = client.get("/api/aqi/history?city=Delhi")
    check("GET /api/aqi/history", r_hist.status_code == 200 and isinstance(r_hist.get_json()["history"], list))

    # 4. User Profile & Family Members
    print("\n[4] User Profile & Family Members")
    r_sess = client.get("/api/user/session")
    sid = r_sess.get_json()["session_id"]
    check("GET /api/user/session", r_sess.status_code == 200 and bool(sid))

    r_prof_save = client.post("/api/user/profile", json={
        "session_id": sid,
        "city": "Delhi",
        "children": 1,
        "adults": 2,
        "elderly": 1,
        "has_respiratory": True
    })
    prof = r_prof_save.get_json()
    check("POST /api/user/profile", r_prof_save.status_code == 200 and prof["profile"]["num_elderly"] == 1)

    r_mem_add = client.post("/api/user/members", json={
        "session_id": sid,
        "name": "Grandma",
        "age_group": "elderly",
        "sensitivity": "respiratory_sensitive"
    })
    mem_json = r_mem_add.get_json()
    check("POST /api/user/members -> 201", r_mem_add.status_code == 201 and len(mem_json["members"]) == 1)
    mem_id = mem_json["member"]["id"]

    r_mem_bad = client.post("/api/user/members", json={
        "session_id": sid, "name": "Bad", "age_group": "alien"
    })
    check("POST /api/user/members invalid age_group -> 400", r_mem_bad.status_code == 400)

    r_mem_del = client.delete(f"/api/user/members/{mem_id}")
    check("DELETE /api/user/members/<id>", r_mem_del.status_code == 200 and r_mem_del.get_json()["success"] is True)

    # 5. Indoor Safety & Alerts
    print("\n[5] Indoor Safety & Alerts")
    r_tips = client.get("/api/indoor/tips?aqi=185&children=1&elderly=1&has_respiratory=true")
    tips_json = r_tips.get_json()
    check("GET /api/indoor/tips", r_tips.status_code == 200 and len(tips_json["tips"]) >= 4 and len(tips_json["family_tips"]) >= 3)

    r_tips_bad = client.get("/api/indoor/tips?aqi=notanumber")
    check("GET /api/indoor/tips invalid aqi -> 400", r_tips_bad.status_code == 400)

    r_alert = client.get("/api/indoor/alert?aqi=320")
    check("GET /api/indoor/alert", r_alert.status_code == 200 and r_alert.get_json()["alert"]["level"] == "emergency")

    r_tips_ai = client.get("/api/indoor/tips?aqi=185&children=1&elderly=1&has_respiratory=true&ai=true")
    tips_ai_json = r_tips_ai.get_json()
    check("GET /api/indoor/tips?ai=true", r_tips_ai.status_code == 200 and tips_ai_json["success"] is True,
          f"ai_generated={tips_ai_json.get('ai_generated')}")

    # 6. Routine Endpoints (handles live or graceful fallback)
    print("\n[6] Daily Routine Endpoints")
    r_routine = client.post("/api/routine/generate", json={
        "session_id": sid,
        "city": "Delhi",
        "children": 1,
        "adults": 2,
        "elderly": 1,
        "has_respiratory": True
    })
    rout_json = r_routine.get_json()
    check("POST /api/routine/generate returns routine_text",
          r_routine.status_code == 200 and bool(rout_json.get("routine_text")),
          f"live={rout_json.get('live')}")

    r_latest = client.get(f"/api/routine/latest?session_id={sid}")
    if rout_json.get("success"):
        check("GET /api/routine/latest", r_latest.status_code == 200 and bool(r_latest.get_json()["routine"]["routine_text"]))
        r_rhist = client.get(f"/api/routine/history?session_id={sid}")
        check("GET /api/routine/history", r_rhist.status_code == 200 and len(r_rhist.get_json()["history"]) >= 1)
    else:
        check("Routine fallback handled gracefully without crash", r_latest.status_code in (200, 404))

    # 7. Chat Endpoints
    print("\n[7] Chatbot Endpoints")
    r_chat_empty = client.post("/api/chat/message", json={"session_id": sid, "message": ""})
    check("POST /api/chat/message empty -> 400", r_chat_empty.status_code == 400)

    r_chat = client.post("/api/chat/message", json={
        "session_id": sid,
        "message": "What is PM2.5?",
        "aqi_context": aqi_json
    })
    chat_json = r_chat.get_json()
    check("POST /api/chat/message returns reply or demo_reply",
          r_chat.status_code == 200 and bool(chat_json.get("reply") or chat_json.get("demo_reply")),
          f"live_ai={chat_json.get('success')}")

    r_chist = client.get(f"/api/chat/history?session_id={sid}")
    check("GET /api/chat/history", r_chist.status_code == 200 and len(r_chist.get_json()["messages"]) >= 1)

    r_clear = client.post("/api/chat/clear", json={"session_id": sid})
    check("POST /api/chat/clear", r_clear.status_code == 200 and r_clear.get_json()["success"] is True)

    # Summary
    print("\n" + "=" * 60)
    passed = sum(1 for s, _ in results if s == PASS)
    failed = sum(1 for s, _ in results if s == FAIL)
    print(f"  Results: {passed} passed, {failed} failed out of {len(results)} checks")
    print("=" * 60 + "\n")

    _temp_dir.cleanup()
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    run_tests()
