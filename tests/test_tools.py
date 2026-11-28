
import json

from src.tools import read_week_calendar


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
