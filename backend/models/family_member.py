"""
models/family_member.py — Family Member CRUD Operations
========================================================
This module handles all database operations for the 'family_members' table.

RELATIONSHIP TO users TABLE:
  Each family member belongs to exactly ONE user profile (many-to-one).
  The user_id column is the "foreign key" that creates this link.

  Example:
    users table:          family_members table:
    id=1, city="Delhi"    id=1, user_id=1, name="Mom",   age_group="adult"
                          id=2, user_id=1, name="Child1", age_group="child"
                          id=3, user_id=1, name="Grandpa",age_group="elderly"

VALID VALUES:
  age_group  : 'child', 'adult', 'elderly'
  sensitivity: 'normal', 'respiratory_sensitive'
"""

from database import get_db_connection

# Valid choices — used for validation before writing to DB
VALID_AGE_GROUPS = ("child", "adult", "elderly")
VALID_SENSITIVITIES = ("normal", "respiratory_sensitive")


# =============================================================
# HELPER: Validate inputs before saving
# =============================================================

def _validate_member_fields(age_group: str, sensitivity: str) -> tuple[bool, str]:
    """
    Validates age_group and sensitivity values before inserting/updating.

    Returns:
        (True, "")          if valid
        (False, error_msg)  if invalid
    """
    if age_group not in VALID_AGE_GROUPS:
        return False, f"age_group must be one of {VALID_AGE_GROUPS}"
    if sensitivity not in VALID_SENSITIVITIES:
        return False, f"sensitivity must be one of {VALID_SENSITIVITIES}"
    return True, ""


# =============================================================
# CREATE
# =============================================================

def add_family_member(user_id: int, name: str,
                      age_group: str = "adult",
                      sensitivity: str = "normal") -> dict:
    """
    Adds a new family member to a user's profile.

    Args:
        user_id     (int): The ID of the parent user profile.
        name        (str): Display name for this member (e.g., "Dad").
        age_group   (str): 'child', 'adult', or 'elderly'.
        sensitivity (str): 'normal' or 'respiratory_sensitive'.

    Returns:
        dict: The newly created family member record.

    Raises:
        ValueError: If age_group or sensitivity values are invalid.

    Example:
        member = add_family_member(1, "Child 1", "child", "normal")
    """
    is_valid, error_msg = _validate_member_fields(age_group, sensitivity)
    if not is_valid:
        raise ValueError(error_msg)

    conn = get_db_connection()
    try:
        cursor = conn.execute(
            """
            INSERT INTO family_members (user_id, name, age_group, sensitivity)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, name, age_group, sensitivity)
        )
        conn.commit()
        new_id = cursor.lastrowid   # Get the auto-assigned ID of the new row
        member = conn.execute(
            "SELECT * FROM family_members WHERE id = ?",
            (new_id,)
        ).fetchone()
        return dict(member)
    finally:
        conn.close()


# =============================================================
# READ
# =============================================================

def get_members_by_user(user_id: int) -> list[dict]:
    """
    Returns all family members belonging to a given user profile.

    Args:
        user_id (int): The parent user's ID.

    Returns:
        list[dict]: A list of family member records (may be empty).

    Example:
        members = get_members_by_user(1)
        # Returns: [{"id": 1, "name": "Mom", "age_group": "adult", ...}, ...]
    """
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM family_members WHERE user_id = ? ORDER BY id ASC",
            (user_id,)
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_member_by_id(member_id: int) -> dict | None:
    """
    Returns a single family member by their primary key ID.

    Args:
        member_id (int): The family member's database ID.

    Returns:
        dict | None: The member record, or None if not found.
    """
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT * FROM family_members WHERE id = ?",
            (member_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_member_summary(user_id: int) -> dict:
    """
    Returns a summary of a family's composition for use in AI prompts.

    This is a convenience function that counts members by age group
    and flags if anyone is respiratory_sensitive.
    Used by the routine generator to build its Gemini prompt in Phase 5.

    Args:
        user_id (int): The parent user's ID.

    Returns:
        dict: Summary with counts and sensitivity flag.

    Example return value:
        {
            "total": 4,
            "children": 1,
            "adults": 2,
            "elderly": 1,
            "has_respiratory_sensitive": True
        }
    """
    members = get_members_by_user(user_id)
    return {
        "total": len(members),
        "children": sum(1 for m in members if m["age_group"] == "child"),
        "adults":   sum(1 for m in members if m["age_group"] == "adult"),
        "elderly":  sum(1 for m in members if m["age_group"] == "elderly"),
        "has_respiratory_sensitive": any(
            m["sensitivity"] == "respiratory_sensitive" for m in members
        )
    }


# =============================================================
# UPDATE
# =============================================================

def update_family_member(member_id: int, name: str = None,
                         age_group: str = None,
                         sensitivity: str = None) -> dict | None:
    """
    Updates one or more fields on a family member record.

    Args:
        member_id   (int): The primary key of the member to update.
        name        (str): New display name (optional).
        age_group   (str): New age group (optional).
        sensitivity (str): New sensitivity category (optional).

    Returns:
        dict | None: The updated record, or None if not found.

    Raises:
        ValueError: If age_group or sensitivity values are invalid.
    """
    # Validate only the fields that were provided
    check_age = age_group if age_group else "adult"
    check_sens = sensitivity if sensitivity else "normal"
    is_valid, error_msg = _validate_member_fields(check_age, check_sens)
    if not is_valid and (age_group or sensitivity):
        raise ValueError(error_msg)

    conn = get_db_connection()
    try:
        fields = []
        values = []

        if name is not None:
            fields.append("name = ?")
            values.append(name)
        if age_group is not None:
            if age_group not in VALID_AGE_GROUPS:
                raise ValueError(f"age_group must be one of {VALID_AGE_GROUPS}")
            fields.append("age_group = ?")
            values.append(age_group)
        if sensitivity is not None:
            if sensitivity not in VALID_SENSITIVITIES:
                raise ValueError(f"sensitivity must be one of {VALID_SENSITIVITIES}")
            fields.append("sensitivity = ?")
            values.append(sensitivity)

        if not fields:
            return get_member_by_id(member_id)

        values.append(member_id)
        sql = f"UPDATE family_members SET {', '.join(fields)} WHERE id = ?"
        conn.execute(sql, values)
        conn.commit()

        updated = conn.execute(
            "SELECT * FROM family_members WHERE id = ?",
            (member_id,)
        ).fetchone()
        return dict(updated) if updated else None
    finally:
        conn.close()


# =============================================================
# DELETE
# =============================================================

def delete_family_member(member_id: int) -> bool:
    """
    Deletes a single family member by their ID.

    Args:
        member_id (int): The primary key of the member to delete.

    Returns:
        bool: True if deleted, False if not found.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM family_members WHERE id = ?",
            (member_id,)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def delete_all_members_for_user(user_id: int) -> int:
    """
    Deletes all family members belonging to a user profile.
    Useful when the user wants to reset their family setup.

    Args:
        user_id (int): The parent user's ID.

    Returns:
        int: Number of members deleted.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM family_members WHERE user_id = ?",
            (user_id,)
        )
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()
