"""
models/aqi_history.py — AQI History CRUD Operations
=====================================================
This module handles all database operations for the 'aqi_history' table.

PURPOSE:
  Every time the app fetches live AQI data from the WAQI API, it saves
  that reading here. This lets us:
    - Show the user a "today's readings" trend without extra API calls
    - Track how air quality changes over time for a city
    - Feed historical context to the Gemini AI in future phases

NOTE: The WAQI API will only be called in Phase 3. For now (Phase 2),
  these functions are ready and waiting to be used by the AQI service.
"""

from database import get_db_connection


# =============================================================
# CREATE
# =============================================================

def save_aqi_reading(city: str, aqi_value: int, category: str,
                     pm25: float = None, pm10: float = None,
                     no2: float = None, o3: float = None,
                     co: float = None, temperature: float = None,
                     humidity: float = None) -> dict:
    """
    Saves a new AQI reading to the database.

    Called by aqi_service.py (Phase 3) each time fresh data is fetched.

    Args:
        city        (str):   City name, e.g., "Delhi".
        aqi_value   (int):   The numeric AQI score (0–500).
        category    (str):   Human-readable label, e.g., "Unhealthy".
        pm25        (float): PM2.5 concentration (µg/m³) — optional.
        pm10        (float): PM10 concentration (µg/m³) — optional.
        no2         (float): Nitrogen dioxide level — optional.
        o3          (float): Ozone level — optional.
        co          (float): Carbon monoxide level — optional.
        temperature (float): Temperature in °C — optional.
        humidity    (float): Relative humidity % — optional.

    Returns:
        dict: The saved AQI record with its assigned database ID.

    Example:
        reading = save_aqi_reading("Delhi", 187, "Unhealthy", pm25=145.3)
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO aqi_history
                (city, aqi_value, category, pm25, pm10, no2, o3, co,
                 temperature, humidity)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (city, aqi_value, category, pm25, pm10, no2, o3, co,
             temperature, humidity)
        )
        conn.commit()
        new_id = cursor.lastrowid
        record = conn.execute(
            "SELECT * FROM aqi_history WHERE id = ?",
            (new_id,)
        ).fetchone()
        return dict(record)
    finally:
        conn.close()


# =============================================================
# READ
# =============================================================

def get_latest_aqi(city: str) -> dict | None:
    """
    Returns the most recent AQI reading saved for a given city.

    Used to display the current AQI without making a fresh API call
    if data was recently fetched.

    Args:
        city (str): City name to look up.

    Returns:
        dict | None: The most recent reading, or None if no data exists.
    """
    conn = get_db_connection()
    try:
        row = conn.execute(
            """
            SELECT * FROM aqi_history
            WHERE city = ?
            ORDER BY fetched_at DESC, id DESC
            LIMIT 1
            """,
            (city,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_aqi_history(city: str, limit: int = 10) -> list[dict]:
    """
    Returns the last N AQI readings for a city, most recent first.

    Used to display trend data on the dashboard.

    Args:
        city  (str): City name.
        limit (int): How many recent records to return. Defaults to 10.

    Returns:
        list[dict]: List of AQI records (may be empty if no data).
    """
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT * FROM aqi_history
            WHERE city = ?
            ORDER BY fetched_at DESC, id DESC
            LIMIT ?
            """,
            (city, limit)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_all_tracked_cities() -> list[str]:
    """
    Returns a list of all unique city names that have AQI records saved.

    Useful for displaying a dropdown of previously searched cities.

    Returns:
        list[str]: Distinct city names, alphabetically sorted.
    """
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT DISTINCT city FROM aqi_history ORDER BY city ASC"
        ).fetchall()
        return [row["city"] for row in rows]
    finally:
        conn.close()


# =============================================================
# DELETE
# =============================================================

def delete_city_history(city: str) -> int:
    """
    Deletes all AQI records for a specific city.

    Args:
        city (str): City name whose history should be cleared.

    Returns:
        int: Number of records deleted.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM aqi_history WHERE city = ?",
            (city,)
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def delete_old_readings(days: int = 7) -> int:
    """
    Deletes AQI readings older than a given number of days.

    Keeps the database from growing too large over time.
    Safe to call automatically in a cleanup routine.

    Args:
        days (int): Records older than this many days are removed.
                    Defaults to 7 (keep one week of history).

    Returns:
        int: Number of records deleted.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            DELETE FROM aqi_history
            WHERE fetched_at < datetime('now', ? || ' days')
            """,
            (f"-{days}",)
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()
