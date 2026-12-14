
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
    """Availability check succeeds with existing data."""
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
    """Missing information triggers a real interrupt and resume."""
    config = {
        "configurable": {
            "thread_id": "test-interrupt-resume"
        }
    }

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
        Command(
            resume={
                "start": "12:00",
                "end": "13:00",
            }
        ),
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
    """Two independent conversations must not share state."""
    config_a = {
        "configurable": {
            "thread_id": "test-session-a"
        }
    }

    config_b = {
        "configurable": {
            "thread_id": "test-session-b"
        }
    }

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
        Command(
            resume={
                "start": "12:00",
                "end": "13:00",
            }
        ),
        config=config_a,
    )

    result_b = graph.invoke(
        Command(
            resume={
                "start": "14:00",
                "end": "15:00",
            }
        ),
        config=config_b,
    )

    assert result_a["day"] == "Monday"
    assert result_b["day"] == "Tuesday"

    assert result_a["start"] == "12:00"
    assert result_b["start"] == "14:00"

    assert result_a["status"] == "success"
    assert result_b["status"] == "success"


def test_langgraph_step_limit_before_loading(monkeypatch):
    """No tool runs if the initial step budget is exhausted."""
    from src import langgraph_agent

    calls = []

    def fake_invoke_tool(name, **kwargs):
        calls.append(name)
        raise AssertionError(
            "A tool was called after the step limit."
        )

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 0,
        },
        config={
            "configurable": {
                "thread_id": "step-limit-zero"
            }
        },
    )

    assert result["status"] == "step_limit_reached"
    assert result["steps"] == 0
    assert calls == []


def test_langgraph_step_limit_before_availability(monkeypatch):
    """Availability is not called after the budget runs out."""
    from src import langgraph_agent

    calls = []
    original = langgraph_agent.invoke_tool

    def tracking_invoke_tool(name, **kwargs):
        calls.append(name)
        return original(name, **kwargs)

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        tracking_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 2,
        },
        config={
            "configurable": {
                "thread_id": "step-limit-after-load"
            }
        },
    )

    assert result["status"] == "step_limit_reached"
    assert result["steps"] == 2
    assert calls == ["read_week_calendar"]


def test_langgraph_retry_recovers(monkeypatch):
    """A temporary failure is followed by a successful retry."""
    from src import langgraph_agent

    original = langgraph_agent.invoke_tool
    calls = []

    def fake_invoke_tool(name, **kwargs):
        if name == "check_availability":
            calls.append(name)

            if len(calls) == 1:
                return {
                    "status": "error",
                    "error_type": "TEMPORARY_ERROR",
                    "message": "Temporary failure.",
                    "retryable": True,
                }

        return original(name, **kwargs)

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
        },
        config={
            "configurable": {
                "thread_id": "retry-recovers"
            }
        },
    )

    assert result["status"] == "success"
    assert result["availability_attempts"] == 2
    assert result["steps"] == 4
    assert len(calls) == 2


def test_langgraph_retry_stops_after_limit(monkeypatch):
    """Repeated temporary failures stop after two attempts."""
    from src import langgraph_agent

    original = langgraph_agent.invoke_tool
    calls = []

    def fake_invoke_tool(name, **kwargs):
        if name == "check_availability":
            calls.append(name)

            return {
                "status": "error",
                "error_type": "TEMPORARY_ERROR",
                "message": "Temporary failure.",
                "retryable": True,
            }

        return original(name, **kwargs)

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
        },
        config={
            "configurable": {
                "thread_id": "retry-limit"
            }
        },
    )

    assert result["status"] == "error"
    assert result["availability_attempts"] == 2
    assert len(calls) == 2


def test_langgraph_retry_respects_step_budget(monkeypatch):
    """A retry must not exceed the remaining step budget."""
    from src import langgraph_agent

    original = langgraph_agent.invoke_tool
    calls = []

    def fake_invoke_tool(name, **kwargs):
        if name == "check_availability":
            calls.append(name)

            return {
                "status": "error",
                "error_type": "TEMPORARY_ERROR",
                "message": "Temporary failure.",
                "retryable": True,
            }

        return original(name, **kwargs)

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 3,
        },
        config={
            "configurable": {
                "thread_id": "retry-step-budget"
            }
        },
    )

    assert result["status"] == "step_limit_reached"
    assert result["steps"] == 3
    assert result["availability_attempts"] == 1
    assert len(calls) == 1


def test_langgraph_reschedule_evaluation(monkeypatch):
    """Conflicting slot triggers suggestions, never a write."""
    from src import langgraph_agent

    original = langgraph_agent.invoke_tool
    calls = []

    def tracking_invoke_tool(name, **kwargs):
        calls.append(name)

        if name == "check_availability":
            return {
                "status": "success",
                "available": False,
                "conflicts": [
                    {
                        "id": "event-1",
                        "day": "Monday",
                        "start": "12:00",
                        "end": "13:00",
                        "fixed": False,
                    }
                ],
            }

        if name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "message": "Suggestions are available.",
                "suggestions": [
                    {
                        "event_id": "event-1",
                        "day": "Monday",
                        "new_start": "14:00",
                        "new_end": "15:00",
                    }
                ],
            }

        return original(name, **kwargs)

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        tracking_invoke_tool,
    )

    result = graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "action": "reschedule",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
        },
        config={
            "configurable": {
                "thread_id": "reschedule-evaluation"
            }
        },
    )

    assert result["status"] == "approval_required"
    assert result["steps"] == 4
    assert result["result"]["possible"] is True

    assert calls == [
        "read_week_calendar",
        "check_availability",
        "evaluate_reschedule",
    ]

    assert "save_calendar_changes" not in calls
