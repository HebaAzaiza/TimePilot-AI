"""TimePilot AI scheduling tools (deterministic mock, local JSON).

All tools return JSON-serializable dictionaries. Invalid inputs are permanent
errors; transient failures are retryable. Read-only operations retry at most
once. Mutating operations are never automatically retried.

Timeout policy: cooperative elapsed-time budgets. Checks run before/after
operations and inside scheduling searches. These checks do NOT forcibly
interrupt a blocked OS file read or an arbitrary blocking Python call.

Approval uses a boolean, not a plan-bound token (proposal-level limitation).
"""

import json
import time
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path

VALID_DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"}
TOOL_TIMEOUT_SECONDS = 5.0
MAX_READ_ATTEMPTS = 2


def _error(kind, message, **extra):
    return {"status": "error", "error_type": kind, "message": message, **extra}


def _deadline():
    return time.monotonic() + TOOL_TIMEOUT_SECONDS


def _expired(deadline):
    return time.monotonic() >= deadline


def _timeout():
    return _error("TIMEOUT", "Tool execution exceeded the configured time budget.", retryable=True)


def _temporary(message, attempts=1):
    return _error("TEMPORARY_ERROR", message, retryable=True, attempts=attempts)


def _parse_time(value):
    if not isinstance(value, str) or len(value) != 5 or value[2] != ":" or not value[:2].isascii() or not value[:2].isdigit() or not value[3:].isascii() or not value[3:].isdigit():
        raise ValueError("Time must use HH:MM format.")
    return datetime.strptime(value, "%H:%M").time()


def read_week_calendar(file_path: str) -> dict:
    """Read a local calendar. Retry a transient OSError once; no write permission."""
    deadline = _deadline()
    if not isinstance(file_path, (str, Path)):
        return _error("INVALID_PATH", "Invalid calendar file path.")
    try:
        path = Path(file_path)
        if not path.is_file():
            return _error("FILE_NOT_FOUND", "Calendar file was not found.")
        for attempt in range(1, MAX_READ_ATTEMPTS + 1):
            if _expired(deadline):
                return _timeout()
            try:
                with path.open("r", encoding="utf-8") as file:
                    calendar = json.load(file)
                if _expired(deadline):
                    return _timeout()
                break
            except OSError:
                if _expired(deadline):
                    return _timeout()
                if attempt == MAX_READ_ATTEMPTS:
                    return _error("READ_ERROR", "Could not read the calendar after retry.", retryable=True, attempts=attempt)
        if not isinstance(calendar, dict):
            return _error("INVALID_DATA", "Calendar must be a JSON object.")
        if not isinstance(calendar.get("events"), list):
            return _error("INVALID_DATA", "Calendar must contain an events list.")
        return {"status": "success", "calendar": calendar}
    except json.JSONDecodeError:
        return _error("INVALID_JSON", "Calendar file contains invalid JSON.")
    except (OSError, TypeError, ValueError):
        return _error("INVALID_PATH", "Invalid calendar file path.")


def _availability_once(calendar, day, start, end, deadline):
    if _expired(deadline):
        return _timeout()
    if not isinstance(day, str) or day not in VALID_DAYS:
        return _error("INVALID_DAY", "Invalid day.")
    try:
        start_time, end_time = _parse_time(start), _parse_time(end)
        if start_time >= end_time:
            raise ValueError("Invalid time range.")
    except (ValueError, TypeError):
        return _error("INVALID_TIME", "Invalid start or end time.")
    if not isinstance(calendar, dict) or not isinstance(calendar.get("events"), list):
        return _error("INVALID_DATA", "Calendar must contain an events list.")
    conflicts = []
    for event in calendar["events"]:
        if _expired(deadline):
            return _timeout()
        if not isinstance(event, dict):
            return _error("INVALID_DATA", "Invalid calendar event.")
        if event.get("day") != day:
            continue
        try:
            event_start, event_end = _parse_time(event["start"]), _parse_time(event["end"])
            if event_start >= event_end:
                raise ValueError("Invalid event time range.")
        except (KeyError, ValueError, TypeError):
            return _error("INVALID_DATA", "Invalid event time.")
        if start_time < event_end and end_time > event_start:
            conflicts.append(event)
    if _expired(deadline):
        return _timeout()
    return {"status": "success", "available": not conflicts, "conflicts": conflicts}


def check_availability(calendar: dict, day: str, start: str, end: str) -> dict:
    """Read-only availability check, with one retry for temporary OSError."""
    deadline = _deadline()
    for attempt in (1, 2):
        try:
            return _availability_once(calendar, day, start, end, deadline)
        except OSError:
            if _expired(deadline):
                return _timeout()
            if attempt == 2:
                return _temporary("Temporary failure while checking availability.", attempts=2)
    return _timeout()


def _reschedule_once(calendar, day, start, end, deadline):
    if _expired(deadline):
        return _timeout()
    availability = check_availability(calendar, day, start, end)
    if availability["status"] != "success":
        return availability
    if availability["available"]:
        return {"status": "success", "possible": True, "message": "Requested time slot is already available.", "suggestions": []}
    conflicts = availability["conflicts"]
    if any(event.get("fixed") is not False for event in conflicts):
        return {"status": "success", "possible": False, "message": "A fixed event blocks the requested time slot.", "suggestions": []}
    requested_start = datetime.strptime(start, "%H:%M")
    requested_end = datetime.strptime(end, "%H:%M")
    suggestions = []
    reserved_slots = [(requested_start, requested_end)]
    for event in conflicts:
        if _expired(deadline):
            return _timeout()
        try:
            event_start = datetime.strptime(event["start"], "%H:%M")
            event_end = datetime.strptime(event["end"], "%H:%M")
        except (KeyError, ValueError, TypeError):
            return _error("INVALID_DATA", "Invalid event time.")
        duration = event_end - event_start
        candidate = datetime.strptime("08:00", "%H:%M")
        workday_end = datetime.strptime("20:00", "%H:%M")
        found = False
        while candidate + duration <= workday_end:
            if _expired(deadline):
                return _timeout()
            candidate_end = candidate + duration
            candidate_start_str = candidate.strftime("%H:%M")
            candidate_end_str = candidate_end.strftime("%H:%M")
            result = check_availability(calendar, day, candidate_start_str, candidate_end_str)
            if result["status"] != "success":
                return result
            other_conflicts = [item for item in result["conflicts"] if item is not event]
            overlaps_reserved = any(candidate < r_end and candidate_end > r_start for r_start, r_end in reserved_slots)
            if not other_conflicts and not overlaps_reserved:
                suggestions.append({"event_id": event.get("id"), "title": event.get("title"), "day": day, "old_start": event["start"], "old_end": event["end"], "new_start": candidate_start_str, "new_end": candidate_end_str})
                reserved_slots.append((candidate, candidate_end))
                found = True
                break
            candidate += timedelta(minutes=30)
        if not found:
            return {"status": "success", "possible": False, "message": "No suitable alternative was found.", "suggestions": []}
    if _expired(deadline):
        return _timeout()
    return {"status": "success", "possible": True, "message": "Rescheduling suggestions are available.", "suggestions": suggestions}


def evaluate_reschedule(calendar: dict, day: str, start: str, end: str) -> dict:
    """Suggest moves without mutation; retry unexpected transient OSError once."""
    deadline = _deadline()
    for attempt in (1, 2):
        try:
            return _reschedule_once(calendar, day, start, end, deadline)
        except OSError:
            if _expired(deadline):
                return _timeout()
            if attempt == 2:
                return _temporary("Temporary failure while evaluating rescheduling.", attempts=2)
    return _timeout()


def save_calendar_changes(calendar: dict, event_id, new_day: str, new_start: str, new_end: str, user_approved: bool = False) -> dict:
    """Apply an approved move to a deep copy; never automatically retry writes."""
    deadline = _deadline()
    if user_approved is not True:
        return _error("APPROVAL_REQUIRED", "User approval is required.")
    if not isinstance(calendar, dict) or not isinstance(calendar.get("events"), list):
        return _error("INVALID_DATA", "Calendar must contain an events list.")
    if not isinstance(event_id, (str, int)) or isinstance(event_id, bool) or event_id == "":
        return _error("INVALID_EVENT_ID", "Invalid event identifier.")
    matching_events = [event for event in calendar["events"] if isinstance(event, dict) and event.get("id") == event_id]
    if len(matching_events) != 1:
        return _error("EVENT_NOT_FOUND", "Event ID was not found or is not unique.")
    event = matching_events[0]
    if event.get("fixed") is not False:
        return _error("FIXED_EVENT", "A fixed event cannot be moved.")
    if _expired(deadline):
        return _timeout()
    other_events = [item for item in calendar["events"] if item is not event]
    try:
        availability = check_availability({"events": other_events}, new_day, new_start, new_end)
    except OSError:
        return _temporary("Temporary failure while checking the proposed change.")
    if availability["status"] != "success":
        return availability
    if not availability["available"]:
        return _error("TIME_CONFLICT", "The proposed time conflicts with another event.")
    if _expired(deadline):
        return _timeout()
    try:
        updated_calendar = deepcopy(calendar)
    except OSError:
        return _temporary("Temporary failure while preparing calendar changes.")
    if _expired(deadline):
        return _timeout()
    for item in updated_calendar["events"]:
        if _expired(deadline):
            return _timeout()
        if isinstance(item, dict) and item.get("id") == event_id:
            item["day"], item["start"], item["end"] = new_day, new_start, new_end
            break
    return {"status": "success", "message": "Calendar change approved and applied.", "calendar": updated_calendar}
