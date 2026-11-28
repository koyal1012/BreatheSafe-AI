"""
database.py — BreatheSafe AI Database Setup
=============================================
This file handles everything related to the SQLite database:
  1. Creating the database file on first run.
  2. Creating all tables (if they don't already exist).
  3. Providing a helper function to get a database connection.
  4. Enabling foreign key enforcement so relationships are maintained.

WHY SQLITE?
  - No installation required — it's built into Python.
  - The entire database is stored in a single .db file.
  - Perfect for a local development project like this challenge app.

HOW IT WORKS:
  - `init_db()` is called once when the Flask app starts.
  - `get_db_connection()` is called whenever a route or service needs
    to read from or write to the database.

TABLES (Phase 2):
  1. users           → Family profile (city, session)
  2. family_members  → Individual members linked to a user profile
  3. daily_routines  → AI-generated schedules stored per session+AQI level
  4. aqi_history     → Historical AQI readings per city
  5. chat_history    → Chatbot conversation messages
"""

import sqlite3
import os
import config

DATABASE_PATH = config.DATABASE_PATH


def get_db_connection():
    """
    Opens and returns a connection to the SQLite database.

    - `row_factory = sqlite3.Row` makes rows behave like dictionaries,
      so you can access columns by name (e.g., row["city"]) instead of
      by index (e.g., row[0]).
    - The caller is responsible for closing the connection after use.

    Returns:
        sqlite3.Connection: An active database connection.
    """
    db_path = DATABASE_PATH or config.DATABASE_PATH
    db_dir = os.path.dirname(os.path.abspath(db_path))
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Enables dict-style column access

    # Enable foreign key enforcement.
    # SQLite does NOT enforce foreign keys by default — this PRAGMA turns it on.
    # It must be called on every new connection (not saved in the DB file).
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def init_db():
    """
    Initializes the database by creating all required tables.

    This function uses CREATE TABLE IF NOT EXISTS, which means:
      - On first run → Tables are created fresh.
      - On subsequent runs → Nothing happens (safe to call repeatedly).

    Tables Created:
      1. users           → Stores family profile information
      2. aqi_history     → Stores past AQI readings for a city
      3. chat_history    → Stores AI chatbot conversation logs
    """
    print("[DB] Initializing database...")

    conn = get_db_connection()
    cursor = conn.cursor()

    # ----------------------------------------------------------
    # TABLE 1: users
    # Stores the family profile set up by the user on first visit.
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT NOT NULL UNIQUE,
            city            TEXT NOT NULL DEFAULT 'Delhi',
            num_children    INTEGER DEFAULT 0,
            num_adults      INTEGER DEFAULT 1,
            num_elderly     INTEGER DEFAULT 0,
            has_respiratory INTEGER DEFAULT 0,  -- 0 = No, 1 = Yes
            created_at      TEXT DEFAULT (datetime('now')),
            updated_at      TEXT DEFAULT (datetime('now'))
        )
    """)
    # COLUMN NOTES:
    # session_id      → A unique ID per browser session (not a login system)
    # has_respiratory → Tracks if anyone in family has breathing sensitivity
    #                   (kept as a simple flag, no medical details stored)

    # ----------------------------------------------------------
    # TABLE 2: family_members
    # Stores individual people within a family profile.
    # Each row is ONE person, linked back to the users table via user_id.
    #
    # RELATIONSHIP: users (1) ----< family_members (many)
    #   One user profile can have many family members.
    #   If a user profile is deleted, all their members are deleted too
    #   (ON DELETE CASCADE handles this automatically).
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS family_members (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL,
            name            TEXT NOT NULL DEFAULT 'Member',
            age_group       TEXT NOT NULL DEFAULT 'adult',
            sensitivity     TEXT NOT NULL DEFAULT 'normal',
            created_at      TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)
    # COLUMN NOTES:
    # user_id    → Links this member to a user profile (foreign key)
    # name       → Display name (e.g., "Dad", "Child 1") — no real names required
    # age_group  → One of: 'child', 'adult', 'elderly'
    #              child   = under 12 (more vulnerable to air pollution)
    #              adult   = 13-59   (standard sensitivity)
    #              elderly = 60+     (more vulnerable)
    # sensitivity → One of: 'normal', 'respiratory_sensitive'
    #              We store a category only — no medical diagnosis recorded

    # ----------------------------------------------------------
    # TABLE 3: daily_routines
    # Stores AI-generated daily routine schedules.
    # Each routine is linked to a session and was generated for a specific
    # AQI level — so the same family gets different advice on good vs bad days.
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS daily_routines (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT NOT NULL,
            city            TEXT NOT NULL,
            aqi_value       INTEGER NOT NULL,
            aqi_category    TEXT NOT NULL,
            routine_text    TEXT NOT NULL,
            generated_at    TEXT DEFAULT (datetime('now'))
        )
    """)
    # COLUMN NOTES:
    # session_id   → Ties the routine to a user's browser session
    # city         → City this routine was generated for
    # aqi_value    → AQI reading at the time of generation
    # aqi_category → e.g., "Good", "Unhealthy" — for quick display/filtering
    # routine_text → Full AI-generated schedule (stored as text)
    # generated_at → Timestamp when this routine was created

    # ----------------------------------------------------------
    # TABLE 4: aqi_history
    # Stores AQI readings fetched from the WAQI API over time.
    # Useful for showing trends and historical data to the user.
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS aqi_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            city        TEXT NOT NULL,
            aqi_value   INTEGER NOT NULL,
            category    TEXT NOT NULL,          -- e.g., "Good", "Unhealthy"
            pm25        REAL,                   -- Fine particulate matter
            pm10        REAL,                   -- Coarse particulate matter
            no2         REAL,                   -- Nitrogen dioxide
            o3          REAL,                   -- Ozone
            co          REAL,                   -- Carbon monoxide
            temperature REAL,                   -- °C (from WAQI weather data)
            humidity    REAL,                   -- % relative humidity
            fetched_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    # COLUMN NOTES:
    # pm25, pm10, no2, o3, co → Key pollutants tracked by WAQI API
    # fetched_at → Timestamp of when this reading was recorded

    # ----------------------------------------------------------
    # TABLE 5: chat_history
    # Stores every message in the AI chatbot conversation.
    # Allows Gemini to have context of previous messages.
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT NOT NULL,
            role        TEXT NOT NULL,      -- "user" or "assistant"
            message     TEXT NOT NULL,
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    # COLUMN NOTES:
    # session_id → Links chat history to a specific browser session
    # role       → "user" means the human typed it, "assistant" means AI responded

    # Save all changes and close the connection
    conn.commit()
    conn.close()

    print("[DB] Database initialized. Tables ready.")
