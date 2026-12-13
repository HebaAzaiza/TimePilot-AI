
"""
TimePilot AI - Agent Loop

A rule-based scheduling agent that:
1. Reads a session calendar.
2. Selects the appropriate scheduling tool.
3. Records execution traces.
4. Stops safely on errors or approval requests.

This version uses deterministic rules, not an LLM.
"""

from copy import deepcopy
from secrets import token_urlsafe, compare_digest

from src.state import StateManager
from src.validated_tools import (
    read_week_calendar,
    check_availability,
    evaluate_reschedule,
    save_calendar_changes,
)


class TimePilotAgent:
    """Coordinate scheduling tools for independent sessions."""

    def __init__(self, state_manager=None, max_steps=6):
        self.state = (
            state_manager
            if state_manager is not None
            else StateManager()
        )
        self.max_steps = max_steps

    def start_session(self, session_id, file_path):
        """
        Load a calendar into an independent session.

        Record a trace when calendar loading fails.
        The calendar tool handles its own retry logic.
        """

        result = read_week_calendar(file_path)

        if result["status"] != "success":
            trace_entry = {
                "step": 1,
                "tool": "read_week_calendar",
                "status": "error",
                "result": deepcopy(result)
            }

            return {
                "status": "error",
                "message": "Calendar loading failed. Session not started.",
                "steps": 1,
                "trace": [trace_entry],
                "result": deepcopy(result)
            }

        return self.state.create_session(
            session_id, result["calendar"]
        )

    def run(self, session_id, request):
        """
        Process one structured scheduling request.

        Supported actions:
            check
            reschedule
            apply_change
        """

        trace = []
        steps = 0

        def record(tool, result):
            nonlocal steps
            steps += 1
            trace.append({
                "step": steps,
                "tool": tool,
                "status": result.get("status"),
                "result": deepcopy(result)
            })

        def finish(status, message, result=None):
            response = {
                "status": status,
                "message": message,
                "steps": steps,
                "trace": deepcopy(trace)
            }

            if result is not None:
                response["result"] = deepcopy(result)

            # Never store approval tokens in the persistent session history.
            safe_request = deepcopy(request)
            safe_request.pop("approval_token", None)
            safe_response = deepcopy(response)
            safe_response.pop("approval_token", None)
            self.state.add_history(
                session_id, {"request": safe_request, "response": safe_response}
            )

            return response

        if not isinstance(request, dict):
            return {
                "status": "error",
                "error_type": "INVALID_REQUEST",
                "message": "Request must be a dictionary.",
                "trace": []
            }

        session_result = self.state.get_calendar(session_id)

        if session_result["status"] != "success":
            return {
                "status": "error",
                "error_type": "SESSION_NOT_FOUND",
                "message": "Session does not exist.",
                "trace": []
            }

        calendar = session_result["calendar"]
        action = request.get("action")

        if action not in {
            "check",
            "reschedule",
            "apply_change"
        }:
            return finish(
                "error",
                "Unsupported scheduling action."
            )

        if steps >= self.max_steps:
            return finish("stopped", "Maximum number of steps reached.")

        # Tool 1 was called during session initialization.

        if action in {"check", "reschedule"}:
            availability = check_availability(
                calendar,
                request.get("day"),
                request.get("start"),
                request.get("end")
            )

            record("check_availability", availability)

            if availability["status"] != "success":
                return finish(
                    "error",
                    "Availability check failed.",
                    availability
                )

            if action == "check":
                return finish(
                    "success",
                    "Availability check completed.",
                    availability
                )

            if availability["available"]:
                return finish(
                    "success",
                    "Requested time is already available.",
                    availability
                )

            if steps >= self.max_steps:
                return finish(
                    "stopped",
                    "Maximum number of steps reached."
                )

            suggestions = evaluate_reschedule(
                calendar,
                request.get("day"),
                request.get("start"),
                request.get("end")
            )

            record("evaluate_reschedule", suggestions)

            if suggestions["status"] != "success":
                return finish(
                    "error",
                    "Rescheduling evaluation failed.",
                    suggestions
                )

            if not suggestions["possible"]:
                return finish(
                    "stopped",
                    "No safe rescheduling option was found.",
                    suggestions
                )

            # Only one pending proposal is valid per session.
            plan_id = token_urlsafe(16)
            approval_token = token_urlsafe(32)
            self.state.set_pending_plan(session_id, {
                "plan_id": plan_id,
                "approval_token": approval_token,
                "suggestions": deepcopy(suggestions["suggestions"]),
                "calendar_snapshot": deepcopy(calendar),
            })
            response = finish(
                "approval_required",
                "Suggestions are ready. User approval is required.",
                suggestions
            )
            response["plan_id"] = plan_id
            response["approval_token"] = approval_token
            return response

        # Tool 4: Apply an explicitly approved change.

        if action == "apply_change":
            if request.get("user_approved") is not True:
                return finish(
                    "approval_required",
                    "Explicit user approval is required."
                )

            pending_result = self.state.get_pending_plan(session_id)
            plan = pending_result.get("plan")
            supplied_id = request.get("plan_id")
            supplied_token = request.get("approval_token")
            if (not plan or not isinstance(supplied_id, str)
                    or not isinstance(supplied_token, str)
                    or not compare_digest(supplied_id, plan["plan_id"])
                    or not compare_digest(supplied_token, plan["approval_token"])):
                return finish("error", "Invalid or missing plan approval.",
                              {"status": "error", "error_type": "INVALID_APPROVAL"})

            proposed = any(
                suggestion["event_id"] == request.get("event_id")
                and suggestion["day"] == request.get("new_day")
                and suggestion["new_start"] == request.get("new_start")
                and suggestion["new_end"] == request.get("new_end")
                for suggestion in plan["suggestions"]
            )
            if not proposed or calendar != plan["calendar_snapshot"]:
                return finish("error", "Approval does not match the pending proposal.",
                              {"status": "error", "error_type": "PLAN_MISMATCH"})

            result = save_calendar_changes(
                calendar=calendar,
                event_id=request.get("event_id"),
                new_day=request.get("new_day"),
                new_start=request.get("new_start"),
                new_end=request.get("new_end"),
                user_approved=True
            )

            record("save_calendar_changes", result)

            if result["status"] != "success":
                return finish(
                    "error",
                    "Calendar change was rejected.",
                    result
                )

            update_result = self.state.update_calendar(
                session_id,
                result["calendar"]
            )

            if update_result["status"] != "success":
                return finish(
                    "error",
                    "Could not update session state.",
                    update_result
                )

            return finish(
                "success",
                "Approved calendar change applied to session.",
                {
                    "calendar": result["calendar"]
                }
            )
