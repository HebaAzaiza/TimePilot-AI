
from pathlib import Path

from langgraph.types import Command
from src import langgraph_agent


CALENDAR_PATH = str(
    Path(__file__).resolve().parents[1]
    / "data"
    / "sample_calendar.json"
)


def test_langgraph_approval_and_save(monkeypatch):
    """Approved change calls the save tool exactly once."""

    calls = []

    proposal = {
        "event_id": "event-1",
        "title": "Study session",
        "day": "Monday",
        "old_start": "12:00",
        "old_end": "13:00",
        "new_start": "14:00",
        "new_end": "15:00",
    }

    def fake_invoke_tool(name, **kwargs):
        calls.append(name)

        if name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if name == "check_availability":
            return {
                "status": "success",
                "available": False,
                "conflicts": [],
            }

        if name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "suggestions": [proposal],
            }

        if name == "save_calendar_changes":
            assert kwargs["user_approved"] is True
            assert kwargs["event_id"] == "event-1"
            assert kwargs["new_day"] == "Monday"
            assert kwargs["new_start"] == "14:00"
            assert kwargs["new_end"] == "15:00"

            return {
                "status": "success",
                "calendar": {
                    "events": [{"id": "event-1"}]
                },
            }

        raise AssertionError(f"Unexpected tool: {name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    test_graph = langgraph_agent.build_graph()

    config = {
        "configurable": {
            "thread_id": "approval-save-test"
        }
    }

    first = test_graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "action": "reschedule_and_apply",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 10,
        },
        config,
    )

    # The graph must pause before saving.
    assert "__interrupt__" in first
    assert "save_calendar_changes" not in calls

    final = test_graph.invoke(
        Command(
            resume={
                "approved": True,
                "event_id": "event-1",
            }
        ),
        config,
    )

    assert final["status"] == "success"
    assert calls.count("save_calendar_changes") == 1
    assert final["calendar"]["events"][0]["id"] == "event-1"


def test_langgraph_rejection_never_saves(monkeypatch):
    """Rejected change must not call the save tool."""

    calls = []

    def fake_invoke_tool(name, **kwargs):
        calls.append(name)

        if name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if name == "check_availability":
            return {
                "status": "success",
                "available": False,
                "conflicts": [],
            }

        if name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "suggestions": [
                    {
                        "event_id": "event-1",
                        "title": "Study session",
                        "day": "Monday",
                        "old_start": "12:00",
                        "old_end": "13:00",
                        "new_start": "14:00",
                        "new_end": "15:00",
                    }
                ],
            }

        raise AssertionError(f"Unexpected tool: {name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    test_graph = langgraph_agent.build_graph()

    config = {
        "configurable": {
            "thread_id": "approval-reject-test"
        }
    }

    first = test_graph.invoke(
        {
            "calendar_path": CALENDAR_PATH,
            "action": "reschedule_and_apply",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 10,
        },
        config,
    )

    # The graph pauses for approval.
    assert "__interrupt__" in first

    final = test_graph.invoke(
        Command(
            resume={
                "approved": False,
            }
        ),
        config,
    )

    assert final["status"] == "rejected"
    assert "save_calendar_changes" not in calls
