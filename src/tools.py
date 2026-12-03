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
            return {
                "status": "error",
                "error_type": "INVALID_PATH",
                "message": "Invalid calendar file path."
            }

        path = Path(file_path)

        if not path.is_file():
            return {
                "status": "error",
                "error_type": "FILE_NOT_FOUND",
                "message": "Calendar file was not found."
            }

        for attempt in range(2):
            try:
                with path.open("r", encoding="utf-8") as file:
                    calendar = json.load(file)
                break
            except OSError:
                if attempt == 1:
                    return {
                        "status": "error",
                        "error_type": "READ_ERROR",
                        "retryable": True,
                        "attempts": 2,
                        "message": "Could not read the calendar after retry."
                    }

        if not isinstance(calendar, dict):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Calendar must be a JSON object."
            }

        if not isinstance(calendar.get("events"), list):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Calendar must contain an events list."
            }

        return {"status": "success", "calendar": calendar}

    except json.JSONDecodeError:
        return {
            "status": "error",
            "error_type": "INVALID_JSON",
            "message": "Calendar file contains invalid JSON."
        }
    except (OSError, TypeError, ValueError):
        return {
            "status": "error",
            "error_type": "INVALID_PATH",
            "message": "Invalid calendar file path."
        }


# ---------------------------------
# Tool 2: check_availability
# ---------------------------------

def check_availability(
    calendar: dict,
    day: str,
    start: str,
    end: str
) -> dict:
    """Check whether a requested time slot is available."""
    if not isinstance(day, str) or day not in VALID_DAYS:
        return {
            "status": "error",
            "error_type": "INVALID_DAY",
            "message": "Invalid day."
        }

    try:
        start_time = _parse_time(start)
        end_time = _parse_time(end)

        if start_time >= end_time:
            raise ValueError("Invalid time range.")
    except (ValueError, TypeError):
        return {
            "status": "error",
            "error_type": "INVALID_TIME",
            "message": "Invalid start or end time."
        }
    except OSError:
        return {
            "status": "error",
            "error_type": "TEMPORARY_ERROR",
            "retryable": True,
            "message": "Temporary failure while checking availability."
        }

    if (
        not isinstance(calendar, dict)
        or not isinstance(calendar.get("events"), list)
    ):
        return {
            "status": "error",
            "error_type": "INVALID_DATA",
            "message": "Calendar must contain an events list."
        }

    conflicts = []

    for event in calendar["events"]:
        if not isinstance(event, dict):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Invalid calendar event."
            }

        if event.get("day") != day:
            continue

        try:
            event_start = _parse_time(event["start"])
            event_end = _parse_time(event["end"])

            if event_start >= event_end:
                raise ValueError("Invalid event time range.")
        except (KeyError, ValueError, TypeError):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Invalid event time."
            }
        except OSError:
            return {
                "status": "error",
                "error_type": "TEMPORARY_ERROR",
                "retryable": True,
                "message": "Temporary failure while checking event times."
            }

        if start_time < event_end and end_time > event_start:
            conflicts.append(event)

    return {
        "status": "success",
        "available": len(conflicts) == 0,
        "conflicts": conflicts
    }


# ---------------------------------
# Tool 3: evaluate_reschedule
# ---------------------------------

def evaluate_reschedule(
    calendar: dict,
    day: str,
    start: str,
    end: str
) -> dict:
    """Suggest alternative times without modifying the original calendar."""
    try:
        availability = check_availability(calendar, day, start, end)
    except OSError:
        return {
            "status": "error",
            "error_type": "TEMPORARY_ERROR",
            "retryable": True,
            "message": "Temporary failure while evaluating rescheduling."
        }

    if availability["status"] != "success":
        return availability

    if availability["available"]:
        return {
            "status": "success",
            "possible": True,
            "message": "Requested time slot is already available.",
            "suggestions": []
        }

    conflicts = availability["conflicts"]

    if any(event.get("fixed") is not False for event in conflicts):
        return {
            "status": "success",
            "possible": False,
            "message": "A fixed event blocks the requested time slot.",
            "suggestions": []
        }

    requested_start = datetime.strptime(start, "%H:%M")
    requested_end = datetime.strptime(end, "%H:%M")

    suggestions = []
    reserved_slots = [(requested_start, requested_end)]

    for event in conflicts:
        try:
            event_start = datetime.strptime(event["start"], "%H:%M")
            event_end = datetime.strptime(event["end"], "%H:%M")
        except (KeyError, ValueError, TypeError):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Invalid event time."
            }

        duration = event_end - event_start
        found = False
        candidate = datetime.strptime("08:00", "%H:%M")
        workday_end = datetime.strptime("20:00", "%H:%M")

        while candidate + duration <= workday_end:
            candidate_end = candidate + duration
            candidate_start_str = candidate.strftime("%H:%M")
            candidate_end_str = candidate_end.strftime("%H:%M")

            try:
                result = check_availability(
                    calendar, day, candidate_start_str, candidate_end_str
                )
            except OSError:
                return {
                    "status": "error",
                    "error_type": "TEMPORARY_ERROR",
                    "retryable": True,
                    "message": "Temporary failure while checking alternatives."
                }

            if result["status"] != "success":
                return result

            other_conflicts = [
                item for item in result["conflicts"] if item is not event
            ]

            overlaps_reserved = any(
                candidate < reserved_end and candidate_end > reserved_start
                for reserved_start, reserved_end in reserved_slots
            )

            if not other_conflicts and not overlaps_reserved:
                suggestions.append({
                    "event_id": event.get("id"),
                    "title": event.get("title"),
                    "day": day,
                    "old_start": event["start"],
                    "old_end": event["end"],
                    "new_start": candidate_start_str,
                    "new_end": candidate_end_str
                })
                reserved_slots.append((candidate, candidate_end))
                found = True
                break

            candidate += timedelta(minutes=30)

        if not found:
            return {
                "status": "success",
                "possible": False,
                "message": "No suitable alternative was found.",
                "suggestions": []
            }

    return {
        "status": "success",
        "possible": True,
        "message": "Rescheduling suggestions are available.",
        "suggestions": suggestions
    }


# ---------------------------------
# Tool 4: save_calendar_changes
# ---------------------------------

def save_calendar_changes(
    calendar: dict,
    event_id,
    new_day: str,
    new_start: str,
    new_end: str,
    user_approved: bool = False
) -> dict:
    """Apply an approved change to a flexible event; do not mutate input."""
    if user_approved is not True:
        return {
            "status": "error",
            "error_type": "APPROVAL_REQUIRED",
            "message": "User approval is required."
        }

    if (
        not isinstance(calendar, dict)
        or not isinstance(calendar.get("events"), list)
    ):
        return {
            "status": "error",
            "error_type": "INVALID_DATA",
            "message": "Calendar must contain an events list."
        }

    if (
        not isinstance(event_id, (str, int))
        or isinstance(event_id, bool)
        or event_id == ""
    ):
        return {
            "status": "error",
            "error_type": "INVALID_EVENT_ID",
            "message": "Invalid event identifier."
        }

    matching_events = [
        event for event in calendar["events"]
        if isinstance(event, dict) and event.get("id") == event_id
    ]

    if len(matching_events) != 1:
        return {
            "status": "error",
            "error_type": "EVENT_NOT_FOUND",
            "message": "Event ID was not found or is not unique."
        }

    event = matching_events[0]

    if event.get("fixed") is not False:
        return {
            "status": "error",
            "error_type": "FIXED_EVENT",
            "message": "A fixed event cannot be moved."
        }

    other_events = [
        item for item in calendar["events"] if item is not event
    ]

    try:
        availability = check_availability(
            {"events": other_events}, new_day, new_start, new_end
        )
    except OSError:
        return {
            "status": "error",
            "error_type": "TEMPORARY_ERROR",
            "retryable": True,
            "message": "Temporary failure while checking the proposed change."
        }

    if availability["status"] != "success":
        return availability

    if not availability["available"]:
        return {
            "status": "error",
            "error_type": "TIME_CONFLICT",
            "message": "The proposed time conflicts with another event."
        }

    try:
        updated_calendar = deepcopy(calendar)
    except OSError:
        return {
            "status": "error",
            "error_type": "TEMPORARY_ERROR",
            "retryable": True,
            "message": "Temporary failure while preparing calendar changes."
        }

    for item in updated_calendar["events"]:
        if item.get("id") == event_id:
            item["day"] = new_day
            item["start"] = new_start
            item["end"] = new_end
            break

    return {
        "status": "success",
        "message": "Calendar change approved and applied.",
        "calendar": updated_calendar
    }
