
from src.langgraph_agent import model_decision


def test_available_slot_finishes():
    state = {
        "action": "check",
        "result": {"status": "success", "available": True},
        "steps": 2,
        "max_steps": 10,
    }

    decision = model_decision(state)

    assert decision["next_action"] == "finish"
    assert decision["decision_reason"]


def test_conflict_triggers_reschedule():
    state = {
        "action": "reschedule",
        "result": {"status": "success", "available": False},
        "steps": 2,
        "max_steps": 10,
    }

    decision = model_decision(state)

    assert decision["next_action"] == "evaluate_reschedule"
    assert decision["decision_reason"]


def test_step_limit_stops_agent():
    state = {
        "action": "reschedule",
        "result": {"status": "success", "available": False},
        "steps": 10,
        "max_steps": 10,
    }

    decision = model_decision(state)

    assert decision["next_action"] == "step_limit_reached"
    assert decision["decision_reason"]


def test_graph_contains_model_tools_loop():
    from src.langgraph_agent import graph

    graph_structure = graph.get_graph()

    assert "model_decision" in graph_structure.nodes

    edges = {
        (edge.source, edge.target)
        for edge in graph_structure.edges
    }

    assert ("check_availability", "model_decision") in edges
    assert ("model_decision", "check_availability") in edges
    assert ("model_decision", "evaluate_reschedule") in edges
    assert ("model_decision", "finish") in edges


def test_temporary_failure_allows_retry():
    state = {
        "action": "check",
        "result": {
            "status": "error",
            "retryable": True,
        },
        "availability_attempts": 1,
        "steps": 2,
        "max_steps": 10,
    }

    decision = model_decision(state)

    assert decision["next_action"] == "check_availability"


def test_retry_limit_stops_retrying():
    state = {
        "action": "check",
        "result": {
            "status": "error",
            "retryable": True,
        },
        "availability_attempts": 2,
        "steps": 3,
        "max_steps": 10,
    }

    decision = model_decision(state)

    assert decision["next_action"] == "finish"



def test_graph_retries_temporary_tool_failure(monkeypatch):
    from src import langgraph_agent

    calls = {"availability": 0}

    def fake_invoke_tool(tool_name, **kwargs):
        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            calls["availability"] += 1

            if calls["availability"] == 1:
                return {
                    "status": "error",
                    "retryable": True,
                }

            return {
                "status": "success",
                "available": True,
            }

        raise AssertionError(f"Unexpected tool: {tool_name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "check",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 10,
        },
        config={"configurable": {"thread_id": "retry-test-01"}},
    )

    assert calls["availability"] == 2
    assert result["status"] == "success"
    assert result["next_action"] == "finish"
    assert result["availability_attempts"] == 2


def test_graph_evaluates_calendar_conflict(monkeypatch):
    from src import langgraph_agent

    calls = []

    def fake_invoke_tool(tool_name, **kwargs):
        calls.append(tool_name)

        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            return {
                "status": "success",
                "available": False,
            }

        if tool_name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": False,
                "suggestions": [],
            }

        raise AssertionError(f"Unexpected tool: {tool_name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "reschedule",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 10,
        },
        config={
            "configurable": {
                "thread_id": "conflict-test-01"
            }
        },
    )

    assert calls == [
        "read_week_calendar",
        "check_availability",
        "evaluate_reschedule",
    ]

    assert result["status"] == "stopped"
    assert result["result"]["possible"] is False
    assert result["decision_reason"] == (
        "A conflict requires evaluating flexible events."
    )

def test_graph_does_not_save_without_approval(monkeypatch):
    from src import langgraph_agent
    from langgraph.types import Command

    calls = []

    def fake_invoke_tool(tool_name, **kwargs):
        calls.append(tool_name)

        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            return {
                "status": "success",
                "available": False,
            }

        if tool_name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "suggestions": [
                    {
                        "event_id": "event-1",
                        "day": "Tuesday",
                        "new_start": "12:00",
                        "new_end": "13:00",
                    }
                ],
            }

        if tool_name == "save_calendar_changes":
            raise AssertionError(
                "Calendar must not be saved without approval!"
            )

        raise AssertionError(f"Unexpected tool: {tool_name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    config = {
        "configurable": {
            "thread_id": "approval-rejection-test-01"
        }
    }

    first_result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "reschedule_and_apply",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 10,
        },
        config=config,
    )

    assert "__interrupt__" in first_result
    assert "save_calendar_changes" not in calls

    final_result = langgraph_agent.graph.invoke(
        Command(resume={"approved": False}),
        config=config,
    )

    assert final_result["status"] == "rejected"
    assert "save_calendar_changes" not in calls


def test_graph_saves_after_explicit_approval(monkeypatch):
    from src import langgraph_agent
    from langgraph.types import Command

    calls = []
    proposal = {
        "event_id": "event-1",
        "day": "Tuesday",
        "new_start": "12:00",
        "new_end": "13:00",
    }

    def fake_invoke_tool(tool_name, **kwargs):
        calls.append((tool_name, kwargs))

        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            return {
                "status": "success",
                "available": False,
            }

        if tool_name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "suggestions": [proposal],
            }

        if tool_name == "save_calendar_changes":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        raise AssertionError(f"Unexpected tool: {tool_name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    config = {
        "configurable": {
            "thread_id": "approval-success-test-01"
        }
    }

    first_result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "reschedule_and_apply",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 10,
        },
        config=config,
    )

    assert "__interrupt__" in first_result

    assert not any(
        name == "save_calendar_changes"
        for name, _ in calls
    )

    final_result = langgraph_agent.graph.invoke(
        Command(
            resume={
                "approved": True,
                "event_id": "event-1",
            }
        ),
        config=config,
    )

    save_calls = [
        kwargs
        for name, kwargs in calls
        if name == "save_calendar_changes"
    ]

    assert len(save_calls) == 1
    assert save_calls[0]["event_id"] == "event-1"
    assert save_calls[0]["new_day"] == "Tuesday"
    assert save_calls[0]["new_start"] == "12:00"
    assert save_calls[0]["new_end"] == "13:00"
    assert save_calls[0]["user_approved"] is True

    assert final_result["status"] == "success"



def test_graph_rejects_wrong_event_approval(monkeypatch):
    from src import langgraph_agent
    from langgraph.types import Command

    calls = []

    def fake_invoke_tool(tool_name, **kwargs):
        calls.append(tool_name)

        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            return {
                "status": "success",
                "available": False,
            }

        if tool_name == "evaluate_reschedule":
            return {
                "status": "success",
                "possible": True,
                "suggestions": [
                    {
                        "event_id": "event-1",
                        "day": "Tuesday",
                        "new_start": "12:00",
                        "new_end": "13:00",
                    }
                ],
            }

        if tool_name == "save_calendar_changes":
            raise AssertionError(
                "Wrong event approval must not trigger saving!"
            )

        raise AssertionError(f"Unexpected tool: {tool_name}")

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    config = {
        "configurable": {
            "thread_id": "wrong-event-approval-test-01"
        }
    }

    first_result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "reschedule_and_apply",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 10,
        },
        config=config,
    )

    assert "__interrupt__" in first_result

    final_result = langgraph_agent.graph.invoke(
        Command(
            resume={
                "approved": True,
                "event_id": "event-999",
            }
        ),
        config=config,
    )

    assert final_result["status"] == "rejected"
    assert "save_calendar_changes" not in calls



def test_graph_stops_when_step_budget_reached(monkeypatch):
    from src import langgraph_agent

    calls = []

    def fake_invoke_tool(tool_name, **kwargs):
        calls.append(tool_name)

        if tool_name == "read_week_calendar":
            return {
                "status": "success",
                "calendar": {"events": []},
            }

        if tool_name == "check_availability":
            return {
                "status": "success",
                "available": False,
            }

        raise AssertionError(
            f"Unexpected tool after step limit: {tool_name}"
        )

    monkeypatch.setattr(
        langgraph_agent,
        "invoke_tool",
        fake_invoke_tool,
    )

    result = langgraph_agent.graph.invoke(
        {
            "calendar_path": "test_calendar.json",
            "action": "reschedule",
            "day": "Monday",
            "start": "10:00",
            "end": "11:00",
            "steps": 0,
            "max_steps": 3,
        },
        config={
            "configurable": {
                "thread_id": "step-budget-test-01"
            }
        },
    )

    assert result["status"] == "step_limit_reached"
    assert result["steps"] == 3
    assert "evaluate_reschedule" not in calls



def test_gemini_conflict_can_choose_reschedule(monkeypatch):
    from src import langgraph_agent

    monkeypatch.setenv("TIMEPILOT_MODEL_MODE", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fake_gemini(state, allowed_actions):
        assert allowed_actions == ["evaluate_reschedule", "finish"]
        return {
            "next_action": "evaluate_reschedule",
            "decision_reason": "Gemini mock: evaluate conflict",
        }

    monkeypatch.setattr(langgraph_agent, "gemini_decision", fake_gemini)

    result = langgraph_agent.model_decision({
        "action": "reschedule",
        "result": {"status": "success", "available": False},
        "steps": 2,
        "max_steps": 10,
    })

    assert result["next_action"] == "evaluate_reschedule"


def test_gemini_retry_can_choose_finish(monkeypatch):
    from src import langgraph_agent

    monkeypatch.setenv("TIMEPILOT_MODEL_MODE", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def fake_gemini(state, allowed_actions):
        assert allowed_actions == ["check_availability", "finish"]
        return {
            "next_action": "finish",
            "decision_reason": "Gemini mock: stop retrying",
        }

    monkeypatch.setattr(langgraph_agent, "gemini_decision", fake_gemini)

    result = langgraph_agent.model_decision({
        "action": "check",
        "result": {"status": "error", "retryable": True},
        "availability_attempts": 1,
        "steps": 2,
        "max_steps": 10,
    })

    assert result["next_action"] == "finish"


def test_gemini_failure_uses_deterministic_fallback(monkeypatch):
    from src import langgraph_agent

    monkeypatch.setenv("TIMEPILOT_MODEL_MODE", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def failing_gemini(state, allowed_actions):
        raise ValueError("Invalid Gemini response")

    monkeypatch.setattr(langgraph_agent, "gemini_decision", failing_gemini)

    result = langgraph_agent.model_decision({
        "action": "reschedule",
        "result": {"status": "success", "available": False},
        "steps": 2,
        "max_steps": 10,
    })

    assert result["next_action"] == "evaluate_reschedule"
    assert "Gemini fallback" in result["decision_reason"]


def test_gemini_cannot_override_step_limit(monkeypatch):
    from src import langgraph_agent

    monkeypatch.setenv("TIMEPILOT_MODEL_MODE", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def forbidden_call(state, allowed_actions):
        raise AssertionError("Gemini must not run after step limit")

    monkeypatch.setattr(langgraph_agent, "gemini_decision", forbidden_call)

    result = langgraph_agent.model_decision({
        "action": "reschedule",
        "result": {"status": "success", "available": False},
        "steps": 10,
        "max_steps": 10,
    })

    assert result["next_action"] == "step_limit_reached"








