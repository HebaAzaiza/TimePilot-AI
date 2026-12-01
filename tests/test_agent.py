
"""
TimePilot AI - Agent Tests

Tests the scheduling agent loop, approval rules,
execution traces, and session isolation.
"""

import json

from src.agent import TimePilotAgent


def create_agent(tmp_path):
    """Create an agent with a sample calendar."""

    calendar = {
        "events": [
            {
                "id": 1,
                "title": "University Lecture",
                "day": "Monday",
                "start": "09:00",
                "end": "11:00",
                "fixed": True
            },
            {
                "id": 2,
                "title": "Study Session",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "fixed": False
            }
        ]
    }

    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        json.dumps(calendar),
        encoding="utf-8"
    )

    agent = TimePilotAgent()
    result = agent.start_session("session_A", str(file_path))

    assert result["status"] == "success"

    return agent


# ---------------------------------
# Test 1: Available time
# ---------------------------------

def test_agent_available_time(tmp_path):
    agent = create_agent(tmp_path)

    result = agent.run(
        "session_A",
        {
            "action": "check",
            "day": "Monday",
            "start": "14:00",
            "end": "15:00"
        }
    )

    assert result["status"] == "success"
    assert result["result"]["available"] is True
    assert result["steps"] == 1
    assert result["trace"][0]["tool"] == "check_availability"


# ---------------------------------
# Test 2: Rescheduling suggestion
# ---------------------------------

def test_agent_reschedule_suggestion(tmp_path):
    agent = create_agent(tmp_path)

    result = agent.run(
        "session_A",
        {
            "action": "reschedule",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00"
        }
    )

    assert result["status"] == "approval_required"
    assert result["steps"] == 2

    assert result["trace"][0]["tool"] == "check_availability"
    assert result["trace"][1]["tool"] == "evaluate_reschedule"

    assert result["result"]["possible"] is True
    assert len(result["result"]["suggestions"]) == 1


# ---------------------------------
# Test 3: Approval is required
# ---------------------------------

def test_agent_rejects_unapproved_change(tmp_path):
    agent = create_agent(tmp_path)

    result = agent.run(
        "session_A",
        {
            "action": "apply_change",
            "event_id": 2,
            "new_day": "Monday",
            "new_start": "14:00",
            "new_end": "15:00",
            "user_approved": False
        }
    )

    assert result["status"] == "approval_required"

    calendar = agent.state.get_calendar("session_A")["calendar"]
    assert calendar["events"][1]["start"] == "12:00"


# ---------------------------------
# Test 4: Approved calendar change
# ---------------------------------

def test_agent_applies_approved_change(tmp_path):
    agent = create_agent(tmp_path)

    result = agent.run(
        "session_A",
        {
            "action": "apply_change",
            "event_id": 2,
            "new_day": "Monday",
            "new_start": "14:00",
            "new_end": "15:00",
            "user_approved": True
        }
    )

    assert result["status"] == "success"
    assert result["steps"] == 1
    assert result["trace"][0]["tool"] == "save_calendar_changes"

    calendar = agent.state.get_calendar("session_A")["calendar"]
    assert calendar["events"][1]["start"] == "14:00"
    assert calendar["events"][1]["end"] == "15:00"


# ---------------------------------
# Test 5: Fixed event cannot move
# ---------------------------------

def test_agent_rejects_fixed_event(tmp_path):
    agent = create_agent(tmp_path)

    result = agent.run(
        "session_A",
        {
            "action": "apply_change",
            "event_id": 1,
            "new_day": "Monday",
            "new_start": "14:00",
            "new_end": "16:00",
            "user_approved": True
        }
    )

    assert result["status"] == "error"
    assert result["result"]["error_type"] == "FIXED_EVENT"

    calendar = agent.state.get_calendar("session_A")["calendar"]
    assert calendar["events"][0]["start"] == "09:00"


# ---------------------------------
# Test 6: Maximum steps
# ---------------------------------

def test_agent_stops_at_step_limit(tmp_path):
    agent = create_agent(tmp_path)
    agent.max_steps = 1

    result = agent.run(
        "session_A",
        {
            "action": "reschedule",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00"
        }
    )

    assert result["status"] == "stopped"
    assert result["steps"] == 1
    assert len(result["trace"]) == 1


# ---------------------------------
# Test 7: Session isolation
# ---------------------------------

def test_agent_sessions_are_isolated(tmp_path):
    agent = create_agent(tmp_path)

    # Create a second session with the same original calendar.
    calendar_a = agent.state.get_calendar("session_A")["calendar"]

    result = agent.state.create_session("session_B", calendar_a)
    assert result["status"] == "success"

    # Apply a change only in session A.
    change = agent.run(
        "session_A",
        {
            "action": "apply_change",
            "event_id": 2,
            "new_day": "Monday",
            "new_start": "14:00",
            "new_end": "15:00",
            "user_approved": True
        }
    )

    assert change["status"] == "success"

    updated_a = agent.state.get_calendar("session_A")["calendar"]
    unchanged_b = agent.state.get_calendar("session_B")["calendar"]

    assert updated_a["events"][1]["start"] == "14:00"
    assert unchanged_b["events"][1]["start"] == "12:00"



# ---------------------------------
# Test 8: Temporary calendar read failure
# ---------------------------------

def test_agent_handles_temporary_calendar_failure(tmp_path, monkeypatch):
    """Two temporary read failures must stop session creation safely."""

    from pathlib import Path

    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        json.dumps({"events": []}),
        encoding="utf-8"
    )

    attempts = {"count": 0}

    def simulate_temporary_failure(self, *args, **kwargs):
        attempts["count"] += 1
        raise OSError("Temporary file access failure")

    monkeypatch.setattr(
        Path,
        "open",
        simulate_temporary_failure
    )

    agent = TimePilotAgent()
    result = agent.start_session("failure_session", str(file_path))

    assert result["status"] == "error"
    assert result["steps"] == 1
    assert result["result"]["error_type"] == "READ_ERROR"
    assert result["result"]["attempts"] == 2
    assert result["trace"][0]["tool"] == "read_week_calendar"
    assert result["trace"][0]["status"] == "error"
    assert attempts["count"] == 2

    # The failed session must not be created.
    assert agent.state.get_calendar("failure_session")["status"] == "error"

