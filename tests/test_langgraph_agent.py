
"""First tests for the TimePilot LangGraph."""

from pathlib import Path

from src.langgraph_agent import graph


CALENDAR_PATH = str(
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample_calendar.json"
)


def test_langgraph_success():
    result = graph.invoke({
        "calendar_path": CALENDAR_PATH,
        "day": "Monday",
        "start": "12:00",
        "end": "13:00",
        "steps": 0,
    })

    assert result["status"] == "success"
    assert result["result"]["available"] is True
    assert result["steps"] == 3


def test_langgraph_missing_information():
    result = graph.invoke({
        "calendar_path": CALENDAR_PATH,
        "day": "Monday",
        "steps": 0,
    })

    assert result["status"] == "missing_information"
    assert "start" in result["result"]["missing_fields"]
    assert "end" in result["result"]["missing_fields"]
