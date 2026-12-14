
"""Tests for TimePilot AI LangGraph — Milestone 2."""

from pathlib import Path

from langgraph.types import Command

from src.langgraph_agent import graph


CALENDAR_PATH = str(
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample_calendar.json"
)


def test_langgraph_success():
    """Complete request should finish without interruption."""
    config = {"configurable": {"thread_id": "test-success"}}

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
        },
        config=config,
    )

    assert result["status"] == "success"
    assert result["result"]["available"] is True
    assert result["steps"] == 3
    assert "__interrupt__" not in result


def test_langgraph_interrupt_and_resume():
    """Missing times must cause a real pause and resume."""
    config = {"configurable": {"thread_id": "test-interrupt-resume"}}

    first = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "steps": 0,
        },
        config=config,
    )

    assert "__interrupt__" in first
    assert len(first["__interrupt__"]) == 1

    interruption = first["__interrupt__"][0]
    assert "start" in interruption.value["missing_fields"]
    assert "end" in interruption.value["missing_fields"]

    snapshot = graph.get_state(config)
    assert snapshot.next == ("check_information",)

    resumed = graph.invoke(
        Command(resume={"start": "12:00", "end": "13:00"}),
        config=config,
    )

    assert resumed["status"] == "success"
    assert resumed["start"] == "12:00"
    assert resumed["end"] == "13:00"
    assert resumed["result"]["available"] is True
    assert resumed["steps"] == 3

    final_snapshot = graph.get_state(config)
    assert final_snapshot.next == ()


def test_langgraph_sessions_are_isolated():
    """Two thread IDs must not share scheduling information."""
    config_a = {"configurable": {"thread_id": "test-session-a"}}
    config_b = {"configurable": {"thread_id": "test-session-b"}}

    graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "steps": 0,
        },
        config=config_a,
    )

    graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Tuesday",
            "steps": 0,
        },
        config=config_b,
    )

    result_a = graph.invoke(
        Command(resume={"start": "12:00", "end": "13:00"}),
        config=config_a,
    )

    result_b = graph.invoke(
        Command(resume={"start": "14:00", "end": "15:00"}),
        config=config_b,
    )

    assert result_a["day"] == "Monday"
    assert result_b["day"] == "Tuesday"

    assert result_a["start"] == "12:00"
    assert result_b["start"] == "14:00"

    assert result_a["status"] == "success"
    assert result_b["status"] == "success"
