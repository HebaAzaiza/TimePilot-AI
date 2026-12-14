"""Tests proving contracts are enforced during actual tool invocation."""
from pathlib import Path
from unittest.mock import patch
from src.validated_tools import invoke_tool

CAL = {"events": [{"id": 1, "title": "Study", "day": "Monday", "start": "10:00", "end": "11:00", "fixed": False}]}


def test_invalid_input_never_calls_tool():
    with patch("src.validated_tools.tools.check_availability") as underlying:
        result = invoke_tool("check_availability", calendar=CAL, day="Monday", start="25:00", end="11:00")
        assert result["error_type"] == "INVALID_INPUT"
        underlying.assert_not_called()


def test_invalid_output_detected():
    with patch("src.validated_tools.tools.check_availability", return_value={"status": "success"}):
        result = invoke_tool("check_availability", calendar=CAL, day="Monday", start="12:00", end="13:00")
        assert result["error_type"] == "INVALID_OUTPUT"


def test_unapproved_write_never_calls_tool():
    with patch("src.validated_tools.tools.save_calendar_changes") as underlying:
        result = invoke_tool("save_calendar_changes", calendar=CAL, event_id=1, new_day="Tuesday", new_start="12:00", new_end="13:00", user_approved=False)
        assert result["error_type"] == "APPROVAL_REQUIRED"
        underlying.assert_not_called()


def test_approved_write_runs():
    result = invoke_tool("save_calendar_changes", calendar=CAL, event_id=1, new_day="Tuesday", new_start="12:00", new_end="13:00", user_approved=True)
    assert result["status"] == "success"


def test_path_is_normalized(tmp_path):
    file = tmp_path / "calendar.json"
    file.write_text('{"events": []}', encoding="utf-8")
    assert invoke_tool("read_week_calendar", file_path=file)["status"] == "success"
