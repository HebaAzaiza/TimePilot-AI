"""TimePilot AI — LangGraph implementation for Milestone 2.

Mock routing is the default. Optional Gemini routing is enabled only with
TIMEPILOT_MODEL_MODE=gemini and GEMINI_API_KEY set in the environment.
"""

import json
import os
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
    proposed_change: dict[str, Any]
    next_action: str
    decision_reason: str


def route_before_loading(state: AgentState) -> str:
    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"
    return "load_calendar"


def load_calendar(state: AgentState) -> dict:
    result = invoke_tool("read_week_calendar", file_path=state["calendar_path"])
    if result["status"] != "success":
        return {"status": "error", "result": result, "steps": state.get("steps", 0) + 1}
    return {"calendar": result["calendar"], "status": "calendar_loaded", "steps": state.get("steps", 0) + 1}


def route_after_loading(state: AgentState) -> str:
    if state["status"] == "error":
        return "finish"
    return "check_information"


def check_information(state: AgentState) -> dict:
    missing = [field for field in ("day", "start", "end") if not state.get(field)]
    if missing:
        answer = interrupt({
            "message": "Please provide the missing scheduling information.",
            "missing_fields": missing,
        })
        if not isinstance(answer, dict):
            return {
                "status": "missing_information",
                "result": {"missing_fields": missing, "message": "Resume input must be a dictionary."},
                "steps": state.get("steps", 0) + 1,
            }
        remaining = [field for field in missing if not answer.get(field)]
        if remaining:
            return {
                "status": "missing_information",
                "result": {"missing_fields": remaining, "message": "Some required information is still missing."},
                "steps": state.get("steps", 0) + 1,
            }
        return {
            **{field: answer[field] for field in missing},
            "status": "ready",
            "steps": state.get("steps", 0) + 1,
        }
    return {"status": "ready", "steps": state.get("steps", 0) + 1}


def route_before_tool(state: AgentState) -> str:
    if state.get("status") == "missing_information":
        return "finish"
    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"
    return "check_availability"


def step_limit_reached(state: AgentState) -> dict:
    return {
        "status": "step_limit_reached",
        "result": {"message": "Maximum step budget reached.", "steps_used": state.get("steps", 0)},
    }


def check_availability_node(state: AgentState) -> dict:
    result = invoke_tool(
        "check_availability", calendar=state["calendar"], day=state["day"],
        start=state["start"], end=state["end"],
    )
    attempts = state.get("availability_attempts", 0) + 1
    return {
        "result": result,
        "status": "success" if result["status"] == "success" else "error",
        "steps": state.get("steps", 0) + 1,
        "availability_attempts": attempts,
    }


def mock_model_decision(state: AgentState) -> dict:
    """Original deterministic decision logic, preserved for reproducibility."""
    result = state.get("result", {})
    action = state.get("action", "check")
    steps = state.get("steps", 0)
    max_steps = state.get("max_steps", 10)

    if steps >= max_steps:
        return {
            "next_action": "step_limit_reached",
            "decision_reason": "The maximum step budget has been reached.",
        }
    if result.get("status") != "success":
        if (result.get("retryable") is True
                and state.get("availability_attempts", 0) < MAX_AVAILABILITY_ATTEMPTS):
            return {
                "next_action": "check_availability",
                "decision_reason": "A temporary tool failure allows one retry.",
            }
        return {
            "next_action": "finish",
            "decision_reason": "The tool failed or retry attempts were exhausted.",
        }
    if result.get("available") is True:
        return {"next_action": "finish", "decision_reason": "The requested time slot is available."}
    if (result.get("available") is False
            and action in ("reschedule", "reschedule_and_apply")):
        return {
            "next_action": "evaluate_reschedule",
            "decision_reason": "A conflict requires evaluating flexible events.",
        }
    return {
        "next_action": "finish",
        "decision_reason": "No additional scheduling action is required.",
    }


def gemini_decision(state: AgentState, allowed_actions: list[str]) -> dict:
    """Ask Gemini for a routing choice constrained by deterministic safeguards."""
    from google import genai  # Optional dependency; mock mode needs no Gemini package.

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    context = {
        "action": state.get("action", "check"),
        "steps": state.get("steps", 0),
        "max_steps": state.get("max_steps", 10),
        "availability_attempts": state.get("availability_attempts", 0),
        "tool_result": state.get("result", {}),
    }
    prompt = (
        "You are the routing decision component of a calendar scheduling agent. "
        "Choose only from allowed_actions. Prefer progressing the workflow when safe; "
        "do not claim a tool was executed. Return a JSON object with keys "
        "next_action and decision_reason. Never include any other action.\n"
        f"Allowed actions: {json.dumps(allowed_actions)}\n"
        f"Workflow context: {json.dumps(context, default=str)}"
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    decision = json.loads(response.text or "")
    if not isinstance(decision, dict) or decision.get("next_action") not in allowed_actions:
        raise ValueError("Gemini returned an invalid or unauthorized action.")
    return {
        "next_action": decision["next_action"],
        "decision_reason": "Gemini: " + str(decision.get("decision_reason", "Allowed routing action selected.")),
    }


def model_decision(state: AgentState) -> dict:
    """Optional Gemini routing; deterministic mock remains the safe default."""
    mock = mock_model_decision(state)
    if os.getenv("TIMEPILOT_MODEL_MODE", "mock").lower() != "gemini":
        return mock
    if not os.getenv("GEMINI_API_KEY"):
        return mock

    # Safety-critical stops and all non-branching outcomes remain deterministic.
    if mock["next_action"] == "step_limit_reached":
        return mock
    result = state.get("result", {})
    if mock["next_action"] == "evaluate_reschedule":
        allowed_actions = ["evaluate_reschedule", "finish"]
    elif (result.get("status") != "success"
          and mock["next_action"] == "check_availability"):
        allowed_actions = ["check_availability", "finish"]
    else:
        allowed_actions = ["finish"]

    try:
        return gemini_decision(state, allowed_actions)
    except Exception as exc:
        # Preserve the known-good path if the API is unavailable, rate-limited,
        # returns invalid JSON, or the optional dependency is not installed.
        return {
            **mock,
            "decision_reason": (
                f"Gemini fallback ({type(exc).__name__}); "
                + mock["decision_reason"]
            ),
        }


def route_after_availability(state: AgentState) -> str:
    result = state["result"]
    if result.get("status") == "success":
        if (state.get("action", "check") in ("reschedule", "reschedule_and_apply")
                and result.get("available") is False):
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
    result = invoke_tool(
        "evaluate_reschedule", calendar=state["calendar"], day=state["day"],
        start=state["start"], end=state["end"],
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
        "result": result, "status": status,
        "steps": state.get("steps", 0) + 1, "proposed_change": {},
    }


def route_after_evaluation(state: AgentState) -> str:
    if (state.get("action") == "reschedule_and_apply"
            and state.get("status") == "approval_required"):
        if state.get("steps", 0) >= state.get("max_steps", 10):
            return "step_limit_reached"
        return "request_approval"
    return "finish"


def request_approval(state: AgentState) -> dict:
    suggestions = state["result"]["suggestions"]
    proposal = suggestions[0]
    response = interrupt({
        "message": "Do you approve this calendar change?",
        "proposed_change": proposal,
    })
    next_steps = state.get("steps", 0) + 1
    if not isinstance(response, dict) or response.get("approved") is not True:
        return {
            "status": "rejected",
            "result": {"message": "Calendar change was not approved."},
            "steps": next_steps,
        }
    if response.get("event_id") != proposal["event_id"]:
        return {
            "status": "rejected",
            "result": {"message": "Approval does not match the proposed event."},
            "steps": next_steps,
        }
    return {"status": "approved", "proposed_change": proposal, "steps": next_steps}


def route_after_approval(state: AgentState) -> str:
    if state.get("status") != "approved":
        return "finish"
    if state.get("steps", 0) >= state.get("max_steps", 10):
        return "step_limit_reached"
    return "save_calendar_changes"


def save_calendar_changes_node(state: AgentState) -> dict:
    proposal = state["proposed_change"]
    result = invoke_tool(
        "save_calendar_changes", calendar=state["calendar"],
        event_id=proposal["event_id"], new_day=proposal["day"],
        new_start=proposal["new_start"], new_end=proposal["new_end"],
        user_approved=True,
    )
    update = {
        "result": result,
        "status": "success" if result.get("status") == "success" else "error",
        "steps": state.get("steps", 0) + 1,
        "proposed_change": {},
    }
    if result.get("status") == "success":
        update["calendar"] = result["calendar"]
    return update


def finish(state: AgentState) -> dict:
    return {"status": state["status"]}


def build_graph():
    builder = StateGraph(AgentState)
    builder.add_node("load_calendar", load_calendar)
    builder.add_node("check_information", check_information)
    builder.add_node("check_availability", check_availability_node)
    builder.add_node("model_decision", model_decision)
    builder.add_node("evaluate_reschedule", evaluate_reschedule_node)
    builder.add_node("request_approval", request_approval)
    builder.add_node("save_calendar_changes", save_calendar_changes_node)
    builder.add_node("step_limit_reached", step_limit_reached)
    builder.add_node("finish", finish)

    builder.add_conditional_edges(START, route_before_loading, {
        "load_calendar": "load_calendar", "step_limit_reached": "step_limit_reached",
    })
    builder.add_conditional_edges("load_calendar", route_after_loading, {
        "finish": "finish", "check_information": "check_information",
    })
    builder.add_conditional_edges("check_information", route_before_tool, {
        "finish": "finish", "check_availability": "check_availability",
        "step_limit_reached": "step_limit_reached",
    })
    builder.add_edge("check_availability", "model_decision")
    builder.add_conditional_edges("model_decision", lambda state: state["next_action"], {
        "finish": "finish", "check_availability": "check_availability",
        "evaluate_reschedule": "evaluate_reschedule",
        "step_limit_reached": "step_limit_reached",
    })
    builder.add_conditional_edges("evaluate_reschedule", route_after_evaluation, {
        "finish": "finish", "request_approval": "request_approval",
        "step_limit_reached": "step_limit_reached",
    })
    builder.add_conditional_edges("request_approval", route_after_approval, {
        "finish": "finish", "save_calendar_changes": "save_calendar_changes",
        "step_limit_reached": "step_limit_reached",
    })
    builder.add_edge("save_calendar_changes", "finish")
    builder.add_edge("step_limit_reached", "finish")
    builder.add_edge("finish", END)
    return builder.compile(checkpointer=MemorySaver())


graph = build_graph()
