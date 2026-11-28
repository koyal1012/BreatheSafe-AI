# models/__init__.py
# ===================
# This file marks the 'models' folder as a Python package.
# It also provides convenient one-line imports for other modules.
#
# Instead of writing:
#   from models.user import get_user_by_session
# Other files can write:
#   from models import get_user_by_session
#
# Phase 2 — All models implemented:

from models.user import (
    create_user,
    get_user_by_session,
    get_user_by_id,
    update_user,
    delete_user,
)

from models.family_member import (
    add_family_member,
    get_members_by_user,
    get_member_by_id,
    get_member_summary,
    update_family_member,
    delete_family_member,
    delete_all_members_for_user,
)

from models.aqi_history import (
    save_aqi_reading,
    get_latest_aqi,
    get_aqi_history,
    get_all_tracked_cities,
    delete_city_history,
    delete_old_readings,
)

from models.routine import (
    save_routine,
    get_latest_routine,
    get_routines_for_session,
    get_routine_by_id,
    delete_routine,
    delete_routines_for_session,
)

from models.chat_history import (
    save_message,
    get_chat_history,
    get_recent_messages_for_gemini,
    count_messages,
    delete_chat_history,
)
