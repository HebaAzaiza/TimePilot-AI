
"""TimePilot AI — LangGraph implementation for Milestone 2."""

from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

from src.validated_tools import invoke_tool


MAX_AVAILABILITY_ATTEMPTS = 2


class AgentState(TypedDict, total=False):
    calendar_path: str
    calendar: dict[str, Any]
    action: str
    day: str
    start: str
    end: str
    status: str
    result: dict[str, Any]
    steps: int
    max_steps: int
    availability_attempts: int


def route_before_loading(state: AgentState) -> str:
    """Check the step budget before loading the calendar."""
    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"

    return "load_calendar"


def load_calendar(state: AgentState) -> dict:
    """Load the calendar using the validated tool."""
    result = invoke_tool(
        "read_week_calendar",
        file_path=state["calendar_path"],
    )

    if result["status"] != "success":
        return {
            "status": "error",
            "result": result,
            "steps": state.get("steps", 0) + 1,
        }

    return {
        "calendar": result["calendar"],
        "status": "calendar_loaded",
        "steps": state.get("steps", 0) + 1,
    }


def route_after_loading(state: AgentState) -> str:
    if state["status"] == "error":
        return "finish"

    return "check_information"


def check_information(state: AgentState) -> dict:
    """Pause and resume when scheduling information is missing."""
    missing = [
        field
        for field in ("day", "start", "end")
        if not state.get(field)
    ]

    if missing:
        answer = interrupt({
            "message": "Please provide the missing scheduling information.",
            "missing_fields": missing,
        })

        if not isinstance(answer, dict):
            return {
                "status": "missing_information",
                "result": {
                    "missing_fields": missing,
                    "message": "Resume input must be a dictionary.",
                },
                "steps": state.get("steps", 0) + 1,
            }

        remaining = [
            field
            for field in missing
            if not answer.get(field)
        ]

        if remaining:
            return {
                "status": "missing_information",
                "result": {
                    "missing_fields": remaining,
                    "message": "Some required information is still missing.",
                },
                "steps": state.get("steps", 0) + 1,
            }

        return {
            **{field: answer[field] for field in missing},
            "status": "ready",
            "steps": state.get("steps", 0) + 1,
        }

    return {
        "status": "ready",
        "steps": state.get("steps", 0) + 1,
    }


def route_before_tool(state: AgentState) -> str:
    """Check information and step budget before using a tool."""
    if state.get("status") == "missing_information":
        return "finish"

    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"

    return "check_availability"


def step_limit_reached(state: AgentState) -> dict:
    """Stop safely when the step budget is exhausted."""
    return {
        "status": "step_limit_reached",
        "result": {
            "message": "Maximum step budget reached.",
            "steps_used": state.get("steps", 0),
        },
    }


def check_availability_node(state: AgentState) -> dict:
    """Check availability and record the number of attempts."""
    result = invoke_tool(
        "check_availability",
        calendar=state["calendar"],
        day=state["day"],
        start=state["start"],
        end=state["end"],
    )

    attempts = state.get("availability_attempts", 0) + 1

    return {
        "result": result,
        "status": (
            "success"
            if result["status"] == "success"
            else "error"
        ),
        "steps": state.get("steps", 0) + 1,
        "availability_attempts": attempts,
    }


def route_after_availability(state: AgentState) -> str:
    """Choose retry, rescheduling evaluation, or finish."""
    result = state["result"]

    if result.get("status") == "success":
        if (
            state.get("action", "check") == "reschedule"
            and result.get("available") is False
        ):
            if state.get("steps", 0) >= state.get("max_steps", 10):
                return "step_limit_reached"

            return "evaluate_reschedule"

        return "finish"

    if result.get("retryable") is not True:
        return "finish"

    if state.get("availability_attempts", 0) >= MAX_AVAILABILITY_ATTEMPTS:
        return "finish"

    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"

    return "check_availability"


def evaluate_reschedule_node(state: AgentState) -> dict:
    """Suggest safe changes without modifying the calendar."""
    result = invoke_tool(
        "evaluate_reschedule",
        calendar=state["calendar"],
        day=state["day"],
        start=state["start"],
        end=state["end"],
    )

    if result.get("status") != "success":
        status = "error"
    elif result.get("possible") and result.get("suggestions"):
        status = "approval_required"
    elif result.get("possible"):
        status = "success"
    else:
        status = "stopped"

    return {
        "result": result,
        "status": status,
        "steps": state.get("steps", 0) + 1,
    }


def finish(state: AgentState) -> dict:
    """Keep the final state available to the caller."""
    return {"status": state["status"]}


def build_graph():
    builder = StateGraph(AgentState)

    # Register nodes
    builder.add_node("load_calendar", load_calendar)
    builder.add_node("check_information", check_information)
    builder.add_node("check_availability", check_availability_node)
    builder.add_node("evaluate_reschedule", evaluate_reschedule_node)
    builder.add_node("step_limit_reached", step_limit_reached)
    builder.add_node("finish", finish)

    # Step budget before loading
    builder.add_conditional_edges(
        START,
        route_before_loading,
        {
            "load_calendar": "load_calendar",
            "step_limit_reached": "step_limit_reached",
        },
    )

    # After loading
    builder.add_conditional_edges(
        "load_calendar",
        route_after_loading,
        {
            "finish": "finish",
            "check_information": "check_information",
        },
    )

    # After checking required information
    builder.add_conditional_edges(
        "check_information",
        route_before_tool,
        {
            "finish": "finish",
            "check_availability": "check_availability",
            "step_limit_reached": "step_limit_reached",
        },
    )

    # After availability: retry, evaluate, or finish
    builder.add_conditional_edges(
        "check_availability",
        route_after_availability,
        {
            "finish": "finish",
            "check_availability": "check_availability",
            "evaluate_reschedule": "evaluate_reschedule",
            "step_limit_reached": "step_limit_reached",
        },
    )

    # Rescheduling suggestions do not execute a write
    builder.add_edge("evaluate_reschedule", "finish")

    # Controlled termination
    builder.add_edge("step_limit_reached", "finish")
    builder.add_edge("finish", END)

    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


graph = build_graph()
