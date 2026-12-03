"""Additional TimePilot tests: add to tests/ or run with pytest."""
import json
from pathlib import Path
import src.tools as tools


def test_timeout_availability(monkeypatch):
    monkeypatch.setattr(tools, "_expired", lambda deadline: True)
    result = tools.check_availability({"events": []}, "Monday", "09:00", "10:00")
    assert result["error_type"] == "TIMEOUT"
    assert result["retryable"] is True


def test_timeout_reschedule(monkeypatch):
    monkeypatch.setattr(tools, "_expired", lambda deadline: True)
    result = tools.evaluate_reschedule({"events": []}, "Monday", "09:00", "10:00")
    assert result["error_type"] == "TIMEOUT"


def test_timeout_save_does_not_mutate(monkeypatch):
    calendar = {"events": [{"id": 1, "day": "Monday", "start": "12:00", "end": "13:00", "fixed": False}]}
    monkeypatch.setattr(tools, "_expired", lambda deadline: True)
    result = tools.save_calendar_changes(calendar, 1, "Monday", "14:00", "15:00", True)
    assert result["error_type"] == "TIMEOUT"
    assert calendar["events"][0]["start"] == "12:00"


def test_availability_retry_recovers(monkeypatch):
    original = tools._parse_time
    calls = {"count": 0}
    def flaky(value):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("temporary")
        return original(value)
    monkeypatch.setattr(tools, "_parse_time", flaky)
    result = tools.check_availability({"events": []}, "Monday", "09:00", "10:00")
    assert result["status"] == "success"
    assert calls["count"] == 3


def test_reschedule_retry_recovers(monkeypatch):
    original = tools.check_availability
    calls = {"count": 0}
    def flaky(*args):
        calls["count"] += 1
        if calls["count"] == 1:
            raise OSError("temporary")
        return original(*args)
    monkeypatch.setattr(tools, "check_availability", flaky)
    result = tools.evaluate_reschedule({"events": []}, "Monday", "09:00", "10:00")
    assert result["status"] == "success"
    assert calls["count"] == 2


def test_read_timeout(monkeypatch, tmp_path):
    file_path = tmp_path / "calendar.json"
    file_path.write_text(json.dumps({"events": []}), encoding="utf-8")
    monkeypatch.setattr(tools, "_expired", lambda deadline: True)
    result = tools.read_week_calendar(file_path)
    assert result["error_type"] == "TIMEOUT"
