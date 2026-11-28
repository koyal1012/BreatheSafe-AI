"""
test_phase2.py — Phase 2 Database Model Tests
===============================================
Run this file to verify that all database models work correctly.

HOW TO RUN:
    cd backend
    python test_phase2.py

WHAT IT TESTS:
    1. Database initializes with all 5 tables
    2. User CRUD (create, read, update, delete)
    3. Family Member CRUD + validation + summary
    4. AQI History CRUD + history query
    5. Daily Routine CRUD + latest lookup
    6. Chat History CRUD + Gemini format conversion
    7. Cascade delete (deleting a user removes their family members)
"""

import sys
import os
import tempfile

# Add venv packages to path if present (safe fallback if using system/user Python)
venv_site = os.path.join(os.path.dirname(__file__), "venv", "Lib", "site-packages")
if os.path.isdir(venv_site) and venv_site not in sys.path:
    sys.path.append(venv_site)

import config
import database

# Isolate test data in a temporary SQLite file so real application data is untouched
_temp_dir = tempfile.TemporaryDirectory()
_test_db_path = os.path.join(_temp_dir.name, "test_breathesafe.db")
config.DATABASE_PATH = _test_db_path
database.DATABASE_PATH = _test_db_path

from database import init_db, get_db_connection
from models.user import create_user, get_user_by_session, update_user, delete_user
from models.family_member import (
    add_family_member, get_members_by_user,
    get_member_summary, delete_family_member, VALID_AGE_GROUPS
)
from models.aqi_history import save_aqi_reading, get_latest_aqi, get_aqi_history
from models.routine import save_routine, get_latest_routine, get_routines_for_session
from models.chat_history import (
    save_message, get_chat_history,
    get_recent_messages_for_gemini, count_messages, delete_chat_history
)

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

print("\n" + "="*60)
print("  BreatheSafe AI — Phase 2 Database Tests")
print("="*60)

# ----------------------------------------------------------------
# TEST 1: Database Initialization
# ----------------------------------------------------------------
print("\n[TEST 1] Database Initialization")
init_db()

conn = get_db_connection()
tables = conn.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
).fetchall()
table_names = [t["name"] for t in tables]
conn.close()

EXPECTED_TABLES = {"users", "family_members", "daily_routines", "aqi_history", "chat_history"}
for t in EXPECTED_TABLES:
    check(f"Table '{t}' exists", t in table_names)

# ----------------------------------------------------------------
# TEST 2: User CRUD
# ----------------------------------------------------------------
print("\n[TEST 2] User CRUD")
TEST_SESSION = "test_session_phase2"

# Clean up from any previous test run
delete_user(TEST_SESSION)

# Create
user = create_user(TEST_SESSION, "Delhi")
check("Create user", user is not None and user["session_id"] == TEST_SESSION)
user_id = user["id"]

# Read
fetched = get_user_by_session(TEST_SESSION)
check("Read user by session", fetched is not None and fetched["city"] == "Delhi")

# Update
updated = update_user(TEST_SESSION, city="Mumbai", num_children=1,
                      num_adults=2, num_elderly=1, has_respiratory=0)
check("Update user city", updated["city"] == "Mumbai")
check("Update user family counts", updated["num_children"] == 1 and updated["num_elderly"] == 1)

# Idempotent create (calling create twice returns existing user)
user2 = create_user(TEST_SESSION, "Kolkata")
check("Idempotent create returns existing", user2["id"] == user_id)

# ----------------------------------------------------------------
# TEST 3: Family Member CRUD + Validation
# ----------------------------------------------------------------
print("\n[TEST 3] Family Member CRUD")

# Add members
mom = add_family_member(user_id, "Mom", "adult", "normal")
child = add_family_member(user_id, "Child 1", "child", "normal")
grandpa = add_family_member(user_id, "Grandpa", "elderly", "respiratory_sensitive")

check("Add adult member", mom["age_group"] == "adult")
check("Add child member", child["age_group"] == "child")
check("Add elderly member", grandpa["sensitivity"] == "respiratory_sensitive")

# Read all
members = get_members_by_user(user_id)
check("Get members returns 3", len(members) == 3)

# Summary
summary = get_member_summary(user_id)
check("Summary: 1 child",   summary["children"] == 1)
check("Summary: 1 adult",   summary["adults"] == 1)
check("Summary: 1 elderly", summary["elderly"] == 1)
check("Summary: respiratory flag", summary["has_respiratory_sensitive"] is True)

# Validation
try:
    add_family_member(user_id, "Invalid", "toddler", "normal")  # bad age_group
    check("Reject invalid age_group", False)
except ValueError:
    check("Reject invalid age_group", True)

# Delete one member
deleted = delete_family_member(grandpa["id"])
check("Delete single member", deleted is True)
check("Members count after delete", len(get_members_by_user(user_id)) == 2)

# ----------------------------------------------------------------
# TEST 4: AQI History CRUD
# ----------------------------------------------------------------
print("\n[TEST 4] AQI History CRUD")

r1 = save_aqi_reading("Delhi", 187, "Unhealthy", pm25=145.3, pm10=210.0, temperature=18.5)
r2 = save_aqi_reading("Delhi", 95, "Moderate",  pm25=65.0,  no2=42.1)
r3 = save_aqi_reading("Mumbai", 55, "Moderate",  pm25=40.0)

check("Save AQI reading", r1["id"] is not None)
check("Save returns city", r1["city"] == "Delhi")

latest = get_latest_aqi("Delhi")
check("Latest AQI for Delhi", latest is not None)
check("Latest is most recent", latest["aqi_value"] == 95)   # r2 was inserted after r1

history = get_aqi_history("Delhi", limit=5)
check("AQI history returns 2 for Delhi", len(history) == 2)

# ----------------------------------------------------------------
# TEST 5: Daily Routine CRUD
# ----------------------------------------------------------------
print("\n[TEST 5] Daily Routine CRUD")

r = save_routine(TEST_SESSION, "Delhi", 187, "Unhealthy",
                 "6:00 AM - Wake up and check AQI\n7:00 AM - Exercise indoors only")
check("Save routine", r["id"] is not None)
check("Routine has session_id", r["session_id"] == TEST_SESSION)

# Save a second routine
save_routine(TEST_SESSION, "Delhi", 50, "Good",
             "6:00 AM - Great day for outdoor walk!")

latest_r = get_latest_routine(TEST_SESSION)
check("Latest routine is most recent", latest_r["aqi_value"] == 50)

all_r = get_routines_for_session(TEST_SESSION)
check("Routine history returns 2", len(all_r) == 2)

# ----------------------------------------------------------------
# TEST 6: Chat History CRUD
# ----------------------------------------------------------------
print("\n[TEST 6] Chat History CRUD")

m1 = save_message(TEST_SESSION, "user", "Is it safe to jog outside today?")
m2 = save_message(TEST_SESSION, "assistant", "With an AQI of 187, outdoor exercise is not recommended.")
m3 = save_message(TEST_SESSION, "user", "What about indoors?")

check("Save user message",     m1["role"] == "user")
check("Save assistant message", m2["role"] == "assistant")

history = get_chat_history(TEST_SESSION)
check("History is in chronological order", history[0]["id"] < history[-1]["id"])
check("All 3 messages saved",  len(history) == 3)

count = count_messages(TEST_SESSION)
check("Count messages = 3", count == 3)

# Gemini format conversion
gemini_msgs = get_recent_messages_for_gemini(TEST_SESSION, limit=2)
check("Gemini format: last 2 messages", len(gemini_msgs) == 2)
check("Gemini role conversion (assistant->model)",
      all(m["role"] in ("user", "model") for m in gemini_msgs))

# Role validation
try:
    save_message(TEST_SESSION, "admin", "Test")  # invalid role
    check("Reject invalid role", False)
except ValueError:
    check("Reject invalid role", True)

# Delete history
deleted_count = delete_chat_history(TEST_SESSION)
check("Delete chat history", deleted_count == 3)
check("History empty after delete", len(get_chat_history(TEST_SESSION)) == 0)

# ----------------------------------------------------------------
# TEST 7: Cascade Delete
# ----------------------------------------------------------------
print("\n[TEST 7] Cascade Delete (user -> family_members)")

before = get_members_by_user(user_id)
check("Members exist before delete", len(before) > 0)

delete_user(TEST_SESSION)
check("User deleted", get_user_by_session(TEST_SESSION) is None)

after = get_members_by_user(user_id)
check("Family members auto-deleted (CASCADE)", len(after) == 0)

# ----------------------------------------------------------------
# SUMMARY
# ----------------------------------------------------------------
print("\n" + "="*60)
passed = sum(1 for s, _ in results if s == PASS)
failed = sum(1 for s, _ in results if s == FAIL)
print(f"  Results: {passed} passed, {failed} failed out of {len(results)} tests")
if failed == 0:
    print("  ALL TESTS PASSED - Phase 2 is complete!")
else:
    print("  SOME TESTS FAILED - Review the [FAIL] lines above.")
print("="*60 + "\n")

_temp_dir.cleanup()
if failed > 0:
    sys.exit(1)
