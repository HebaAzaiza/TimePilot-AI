
"""TimePilot AI — LangGraph implementation for Milestone 2."""

from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from src.validated_tools import invoke_tool


class AgentState(TypedDict, total=False):
    calendar_path: str
    calendar: dict[str, Any]
    day: str
    start: str
    end: str
    status: str
    result: dict[str, Any]
    steps: int


def load_calendar(state: AgentState) -> dict:
    """Load the weekly calendar using the existing validated tool."""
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


def route_after_information(state: AgentState) -> str:
    if state["status"] == "missing_information":
        return "finish"
    return "check_availability"


def check_availability_node(state: AgentState) -> dict:
    """Execute the existing tool with runtime contract validation."""
    result = invoke_tool(
        "check_availability",
        calendar=state["calendar"],
        day=state["day"],
        start=state["start"],
        end=state["end"],
    )

    return {
        "result": result,
        "status": (
            "success"
            if result["status"] == "success"
            else "error"
        ),
        "steps": state.get("steps", 0) + 1,
    }


def finish(state: AgentState) -> dict:
    """Keep the final state available to the caller."""
    return {"status": state["status"]}


def build_graph():
    builder = StateGraph(AgentState)

    builder.add_node("load_calendar", load_calendar)
    builder.add_node("check_information", check_information)
    builder.add_node("check_availability", check_availability_node)
    builder.add_node("finish", finish)

    builder.add_edge(START, "load_calendar")

    builder.add_conditional_edges(
        "load_calendar",
        route_after_loading,
        {
            "finish": "finish",
            "check_information": "check_information",
        },
    )

    builder.add_conditional_edges(
        "check_information",
        route_after_information,
        {
            "finish": "finish",
            "check_availability": "check_availability",
        },
    )

    builder.add_edge("check_availability", "finish")
    builder.add_edge("finish", END)

    checkpointer = MemorySaver()
    return builder.compile(checkpointer=checkpointer)


graph = build_graph()
