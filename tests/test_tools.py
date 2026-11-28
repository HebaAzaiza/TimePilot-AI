
import json

from src.tools import read_week_calendar, check_availability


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
