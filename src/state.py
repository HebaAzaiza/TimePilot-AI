
"""
TimePilot AI - State Management

Keeps calendar data separate between conversations.
Each session has its own independent calendar state.
"""

from copy import deepcopy


class StateManager:
    """Manage independent calendar states for different sessions."""

    def __init__(self):
        self.sessions = {}

    def create_session(self, session_id: str, calendar: dict) -> dict:
        """Create a new session with its own calendar copy."""

        if not isinstance(session_id, str) or not session_id.strip():
            return {
                "status": "error",
                "error_type": "INVALID_SESSION_ID"
            }

        if (
            not isinstance(calendar, dict)
            or not isinstance(calendar.get("events"), list)
        ):
            return {
                "status": "error",
                "error_type": "INVALID_DATA"
            }

        if session_id in self.sessions:
            return {
                "status": "error",
                "error_type": "SESSION_EXISTS"
            }

        self.sessions[session_id] = {
            "calendar": deepcopy(calendar),
            "history": [],
            "pending_plan": None
        }

        return {"status": "success", "session_id": session_id}

    def get_calendar(self, session_id: str) -> dict:
        """Return a copy of a session's calendar."""

        if session_id not in self.sessions:
            return {
                "status": "error",
                "error_type": "SESSION_NOT_FOUND"
            }

        return {
            "status": "success",
            "calendar": deepcopy(
                self.sessions[session_id]["calendar"]
            )
        }

    def update_calendar(
        self, session_id: str, updated_calendar: dict
    ) -> dict:
        """Update only the specified session."""

        if session_id not in self.sessions:
            return {
                "status": "error",
                "error_type": "SESSION_NOT_FOUND"
            }

        if (
            not isinstance(updated_calendar, dict)
            or not isinstance(updated_calendar.get("events"), list)
        ):
            return {
                "status": "error",
                "error_type": "INVALID_DATA"
            }

        self.sessions[session_id]["calendar"] = deepcopy(
            updated_calendar
        )
        self.sessions[session_id]["pending_plan"] = None

        return {"status": "success"}

    def add_history(self, session_id: str, entry: dict) -> dict:
        """Add an entry to a session's conversation history."""

        if session_id not in self.sessions:
            return {
                "status": "error",
                "error_type": "SESSION_NOT_FOUND"
            }

        self.sessions[session_id]["history"].append(deepcopy(entry))
        return {"status": "success"}

    def get_history(self, session_id: str) -> dict:
        """Return a copy of the session history."""

        if session_id not in self.sessions:
            return {
                "status": "error",
                "error_type": "SESSION_NOT_FOUND"
            }

        return {
            "status": "success",
            "history": deepcopy(
                self.sessions[session_id]["history"]
            )
        }

    def set_pending_plan(self, session_id, plan):
        """Replace the single pending plan in this session."""
        if session_id not in self.sessions:
            return {"status": "error", "error_type": "SESSION_NOT_FOUND"}
        self.sessions[session_id]["pending_plan"] = deepcopy(plan)
        return {"status": "success"}

    def get_pending_plan(self, session_id):
        if session_id not in self.sessions:
            return {"status": "error", "error_type": "SESSION_NOT_FOUND"}
        return {"status": "success", "plan": deepcopy(self.sessions[session_id]["pending_plan"])}

    def clear_pending_plan(self, session_id):
        return self.set_pending_plan(session_id, None)
