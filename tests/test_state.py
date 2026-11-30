
"""
TimePilot AI - State Management Tests

Tests session isolation, input validation,
and independent conversation history.
"""

from src.state import StateManager


def test_sessions_are_isolated():
    """Changes in session A must not affect session B."""

    manager = StateManager()

    original_calendar = {
        "events": [
            {
                "id": 1,
                "title": "Study Session",
                "day": "Monday",
                "start": "09:00",
                "end": "10:00",
                "fixed": False
            }
        ]
    }

    # Create two independent sessions.
    result_a = manager.create_session("session_A", original_calendar)
    result_b = manager.create_session("session_B", original_calendar)

    assert result_a["status"] == "success"
    assert result_b["status"] == "success"

    # Change only session A.
    updated_calendar = manager.get_calendar("session_A")["calendar"]
    updated_calendar["events"][0]["start"] = "11:00"
    updated_calendar["events"][0]["end"] = "12:00"

    result = manager.update_calendar("session_A", updated_calendar)
    assert result["status"] == "success"

    # Verify that session B remains unchanged.
    calendar_a = manager.get_calendar("session_A")["calendar"]
    calendar_b = manager.get_calendar("session_B")["calendar"]

    assert calendar_a["events"][0]["start"] == "11:00"
    assert calendar_b["events"][0]["start"] == "09:00"

    # Original input must also remain unchanged.
    assert original_calendar["events"][0]["start"] == "09:00"


def test_invalid_session_id():
    """A session cannot be created with an empty ID."""

    manager = StateManager()

    result = manager.create_session("", {"events": []})

    assert result["status"] == "error"
    assert result["error_type"] == "INVALID_SESSION_ID"


def test_session_histories_are_isolated():
    """Conversation histories must remain separate."""

    manager = StateManager()

    manager.create_session("session_A", {"events": []})
    manager.create_session("session_B", {"events": []})

    manager.add_history(
        "session_A",
        {"role": "user", "content": "Move my study session"}
    )

    history_a = manager.get_history("session_A")
    history_b = manager.get_history("session_B")

    assert history_a["status"] == "success"
    assert history_b["status"] == "success"

    assert len(history_a["history"]) == 1
    assert history_b["history"] == []
