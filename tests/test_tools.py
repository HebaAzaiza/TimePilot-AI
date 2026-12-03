
import json

from src.tools import (
    read_week_calendar,
    check_availability,
    evaluate_reschedule,
    save_calendar_changes
)

# ---------------------------------
# Tool 1: read_week_calendar
# ---------------------------------

def test_valid_calendar(tmp_path):
    """Test 1: A valid calendar."""
    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        json.dumps({"events": []}),
        encoding="utf-8"
    )

    result = read_week_calendar(str(file_path))

    assert result["status"] == "success"
    assert result["calendar"]["events"] == []


def test_missing_calendar(tmp_path):
    """Test 2: Calendar file does not exist."""
    file_path = tmp_path / "missing.json"

    result = read_week_calendar(str(file_path))

    assert result["status"] == "error"
    assert result["error_type"] == "FILE_NOT_FOUND"


def test_invalid_json(tmp_path):
    """Test 3: Calendar contains invalid JSON."""
    file_path = tmp_path / "invalid.json"
    file_path.write_text(
        '{"events": [invalid]}',
        encoding="utf-8"
    )

    result = read_week_calendar(str(file_path))

    assert result["status"] == "error"
    assert result["error_type"] == "INVALID_JSON"


# ---------------------------------
# Tool 2: check_availability
# ---------------------------------

def test_available_time():
    """Test 4: Requested time is available."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "University Lecture",
                "day": "Monday",
                "start": "09:00",
                "end": "11:00",
                "fixed": True
            }
        ]
    }

    result = check_availability(
        calendar, "Monday", "12:00", "13:00"
    )

    assert result["status"] == "success"
    assert result["available"] is True
    assert result["conflicts"] == []


def test_conflicting_time():
    """Test 5: Requested time conflicts with a lecture."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "University Lecture",
                "day": "Monday",
                "start": "09:00",
                "end": "11:00",
                "fixed": True
            }
        ]
    }

    result = check_availability(
        calendar, "Monday", "10:00", "11:00"
    )

    assert result["status"] == "success"
    assert result["available"] is False
    assert len(result["conflicts"]) == 1


def test_invalid_time():
    """Test 6: End time is earlier than start time."""
    calendar = {"events": []}

    result = check_availability(
        calendar, "Monday", "14:00", "12:00"
    )

    assert result["status"] == "error"
    assert result["error_type"] == "INVALID_TIME"


# ---------------------------------
# Tool 3: evaluate_reschedule
# ---------------------------------

def test_reschedule_flexible_event():
    """Test 7: Suggest moving a flexible event."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "Study Session",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "fixed": False
            }
        ]
    }

    result = evaluate_reschedule(
        calendar, "Monday", "12:00", "13:00"
    )

    assert result["status"] == "success"
    assert result["possible"] is True
    assert len(result["suggestions"]) == 1
    assert result["suggestions"][0]["new_start"] == "08:00"

    # The original calendar must remain unchanged.
    assert calendar["events"][0]["start"] == "12:00"


def test_reschedule_fixed_event():
    """Test 8: A fixed event cannot be moved."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "University Lecture",
                "day": "Monday",
                "start": "09:00",
                "end": "11:00",
                "fixed": True
            }
        ]
    }

    result = evaluate_reschedule(
        calendar, "Monday", "10:00", "11:00"
    )

    assert result["status"] == "success"
    assert result["possible"] is False
    assert result["suggestions"] == []


def test_reschedule_invalid_time():
    """Test 9: Reject an invalid time range."""
    calendar = {"events": []}

    result = evaluate_reschedule(
        calendar, "Monday", "15:00", "12:00"
    )

    assert result["status"] == "error"
    assert result["error_type"] == "INVALID_TIME"




# ---------------------------------
# Tool 4: save_calendar_changes
# ---------------------------------

def test_save_approved_change():
    """Test 10: Save a valid change after user approval."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "Study Session",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "fixed": False
            }
        ]
    }

    result = save_calendar_changes(
        calendar, 1, "Monday", "14:00", "15:00",
        user_approved=True
    )

    assert result["status"] == "success"
    assert result["calendar"]["events"][0]["start"] == "14:00"
    assert result["calendar"]["events"][0]["end"] == "15:00"

    # Original calendar remains unchanged.
    assert calendar["events"][0]["start"] == "12:00"


def test_save_without_approval():
    """Test 11: Reject a change without user approval."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "Study Session",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "fixed": False
            }
        ]
    }

    result = save_calendar_changes(
        calendar, 1, "Monday", "14:00", "15:00",
        user_approved=False
    )

    assert result["status"] == "error"
    assert result["error_type"] == "APPROVAL_REQUIRED"
    assert calendar["events"][0]["start"] == "12:00"


def test_save_fixed_event():
    """Test 12: Reject moving a fixed event."""
    calendar = {
        "events": [
            {
                "id": 1,
                "title": "University Lecture",
                "day": "Monday",
                "start": "09:00",
                "end": "11:00",
                "fixed": True
            }
        ]
    }

    result = save_calendar_changes(
        calendar, 1, "Monday", "12:00", "14:00",
        user_approved=True
    )

    assert result["status"] == "error"
    assert result["error_type"] == "FIXED_EVENT"
    assert calendar["events"][0]["start"] == "09:00"



# ---------------------------------
# Tool 1: Temporary failure test
# ---------------------------------

def test_calendar_temporary_read_failure(tmp_path, monkeypatch):
    """Test 13: Handle a temporary file reading failure."""

    from pathlib import Path

    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        '{"events": []}',
        encoding="utf-8"
    )

    def simulate_read_failure(*args, **kwargs):
        raise OSError("Temporary file access failure")

    monkeypatch.setattr(Path, "open", simulate_read_failure)

    result = read_week_calendar(str(file_path))

    assert result["status"] == "error"
    assert result["error_type"] == "READ_ERROR"



# ---------------------------------
# Tool 2: Invalid calendar event test
# ---------------------------------

def test_availability_invalid_event():
    """Test 14: Handle an event with invalid time data."""

    calendar = {
        "events": [
            {
                "id": 1,
                "title": "Invalid Lecture",
                "day": "Monday",
                "start": "invalid",
                "end": "11:00",
                "fixed": True
            }
        ]
    }

    result = check_availability(
        calendar, "Monday", "10:00", "11:00"
    )

    assert result["status"] == "error"
    assert result["error_type"] == "INVALID_DATA"



# ---------------------------------
# Tool 1: Retry behavior tests
# ---------------------------------

def test_calendar_retry_succeeds(tmp_path, monkeypatch):
    """First read fails temporarily; second attempt succeeds."""
    from pathlib import Path

    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        json.dumps({"events": []}),
        encoding="utf-8"
    )

    original_open = Path.open
    attempts = {"count": 0}

    def fail_once_then_succeed(self, *args, **kwargs):
        attempts["count"] += 1

        if attempts["count"] == 1:
            raise OSError("Temporary read failure")

        return original_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", fail_once_then_succeed)

    result = read_week_calendar(str(file_path))

    assert result["status"] == "success"
    assert result["calendar"]["events"] == []
    assert attempts["count"] == 2


def test_calendar_retry_stops_after_two_attempts(
    tmp_path, monkeypatch
):
    """Two temporary failures result in a safe error."""
    from pathlib import Path

    file_path = tmp_path / "calendar.json"
    file_path.write_text(
        json.dumps({"events": []}),
        encoding="utf-8"
    )

    attempts = {"count": 0}

    def always_fail(self, *args, **kwargs):
        attempts["count"] += 1
        raise OSError("Temporary read failure")

    monkeypatch.setattr(Path, "open", always_fail)

    result = read_week_calendar(str(file_path))

    assert result["status"] == "error"
    assert result["error_type"] == "READ_ERROR"
    assert result["attempts"] == 2
    assert attempts["count"] == 2


# ---------------------------------
# Additional temporary failure tests
# ---------------------------------

def test_availability_temporary_failure(monkeypatch):
    """Tool 2: Handle a simulated temporary processing failure."""
    import src.tools as tools

    def temporary_failure(*args, **kwargs):
        raise OSError("Temporary processing failure")

    monkeypatch.setattr(tools, "_parse_time", temporary_failure)

    result = check_availability(
        {"events": []}, "Monday", "10:00", "11:00"
    )

    assert result["status"] == "error"
    assert result["error_type"] == "TEMPORARY_ERROR"
    assert result["retryable"] is True


def test_reschedule_temporary_failure(monkeypatch):
    """Tool 3: Handle a simulated temporary dependency failure."""
    import src.tools as tools

    def temporary_failure(*args, **kwargs):
        raise OSError("Temporary availability failure")

    monkeypatch.setattr(
        tools, "check_availability", temporary_failure
    )

    result = evaluate_reschedule(
        {"events": []}, "Monday", "10:00", "11:00"
    )

    assert result["status"] == "error"
    assert result["error_type"] == "TEMPORARY_ERROR"
    assert result["retryable"] is True


def test_save_temporary_failure(monkeypatch):
    """Tool 4: Handle a simulated temporary copy failure."""
    import src.tools as tools

    calendar = {
        "events": [
            {
                "id": 1,
                "title": "Study Session",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "fixed": False
            }
        ]
    }

    def temporary_failure(*args, **kwargs):
        raise OSError("Temporary copy failure")

    monkeypatch.setattr(tools, "deepcopy", temporary_failure)

    result = save_calendar_changes(
        calendar, 1, "Monday", "14:00", "15:00",
        user_approved=True
    )

    assert result["status"] == "error"
    assert result["error_type"] == "TEMPORARY_ERROR"
    assert result["retryable"] is True

    # The original calendar must remain unchanged.
    assert calendar["events"][0]["start"] == "12:00"


