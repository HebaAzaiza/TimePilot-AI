"""
TimePilot AI - Scheduling Tool Contracts

All tools return JSON-serializable Python dictionaries.
A successful response contains "status": "success".
An unsuccessful response contains "status": "error", an "error_type",
and a descriptive "message".

Tool 1: read_week_calendar
Description: Load a weekly calendar from a local JSON file.
Input schema: file_path: str or pathlib.Path
Output schema:
    Success: {status: str, calendar: dict}
    Error: {status: str, error_type: str, message: str}
    A temporary READ_ERROR also includes retryable: bool, attempts: int.
Permissions: Read-only file access.
Failure handling: Retry a temporary read error once.

Tool 2: check_availability
Description: Check a time slot for calendar conflicts.
Input schema: calendar: dict, day: str, start: str (HH:MM), end: str (HH:MM)
Output schema:
    Success: {status: str, available: bool, conflicts: list}
    Error: {status: str, error_type: str, message: str}
Permissions: Read-only calendar operation.

Tool 3: evaluate_reschedule
Description: Suggest alternative times for flexible events.
Input schema: calendar: dict, day: str, start: str (HH:MM), end: str (HH:MM)
Output schema:
    Success: {status: str, possible: bool, message: str, suggestions: list}
    Error: {status: str, error_type: str, message: str}
Permissions: Suggestions only; no calendar modification.

Tool 4: save_calendar_changes
Description: Apply an approved change to a flexible event.
Input schema:
    calendar: dict, event_id: str or int, new_day: str,
    new_start: str (HH:MM), new_end: str (HH:MM), user_approved: bool
Output schema:
    Success: {status: str, message: str, calendar: dict}
    Error: {status: str, error_type: str, message: str}
Permissions:
    Explicit user approval is required.
    Fixed events cannot be moved.
    Conflicting changes are rejected.
    The original calendar remains unchanged.

Limitations:
    Only file-reading errors are retried.
    No explicit execution timeout is implemented.
    Approval is represented by a boolean, not a plan-bound approval token.
    Temporary OSError handling is included for the three in-memory tools,
    but it does not imply that those tools have automatic retries.
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from copy import deepcopy


# ---------------------------------
# Shared validation helpers
# ---------------------------------

VALID_DAYS = {
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
}


def _parse_time(value):
    """Parse a strict HH:MM time string."""
    if not isinstance(value, str):
        raise ValueError("Time must be a string.")

    if (
        len(value) != 5
        or value[2] != ":"
        or not value[:2].isdigit()
        or not value[3:].isdigit()
    ):
        raise ValueError("Time must use HH:MM format.")

    return datetime.strptime(value, "%H:%M").time()


# ---------------------------------
# Tool 1: read_week_calendar
# ---------------------------------

def read_week_calendar(file_path: str) -> dict:
    """Read a weekly calendar; retry a temporary file read error once."""
    try:
        if not isinstance(file_path, (str, Path)):
