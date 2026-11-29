
"""
TimePilot AI - Tools

This module contains the scheduling tools used by TimePilot AI.

Planned tools:
1. read_week_calendar
2. check_availability
3. evaluate_reschedule
4. save_calendar_changes
"""

import json
from pathlib import Path


def read_week_calendar(file_path: str) -> dict:
    """
    Read a weekly calendar from a local JSON file.

    Input:
        file_path: Path to the calendar file.

    Output:
        A dictionary with status and calendar data.
    """
    try:
        path = Path(file_path)

        if not path.is_file():
            return {
                "status": "error",
                "error_type": "FILE_NOT_FOUND",
                "message": "Calendar file was not found."
            }

        with path.open("r", encoding="utf-8") as file:
            calendar = json.load(file)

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

        return {
            "status": "success",
            "calendar": calendar
        }

    except json.JSONDecodeError:
        return {
            "status": "error",
            "error_type": "INVALID_JSON",
            "message": "Calendar file contains invalid JSON."
        }

    except OSError:
        return {
            "status": "error",
            "error_type": "READ_ERROR",
            "message": "Could not read the calendar file."
        }



def check_availability(
    calendar: dict,
    day: str,
    start: str,
    end: str
) -> dict:
    """
    Check whether a requested time slot is available.
    """

    from datetime import datetime

    valid_days = {
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    }

    if day not in valid_days:
        return {
            "status": "error",
            "error_type": "INVALID_DAY",
            "message": "Invalid day."
        }

    try:
        start_time = datetime.strptime(start, "%H:%M").time()
        end_time = datetime.strptime(end, "%H:%M").time()

        if start_time >= end_time:
            raise ValueError("Invalid time range")

    except (ValueError, TypeError):
        return {
            "status": "error",
            "error_type": "INVALID_TIME",
            "message": "Invalid start or end time."
        }

    if not isinstance(calendar, dict) or not isinstance(
        calendar.get("events"), list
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
            event_start = datetime.strptime(
                event["start"], "%H:%M"
            ).time()
            event_end = datetime.strptime(
                event["end"], "%H:%M"
            ).time()

            if event_start >= event_end:
                raise ValueError("Invalid event time range")

        except (KeyError, ValueError, TypeError):
            return {
                "status": "error",
                "error_type": "INVALID_DATA",
                "message": "Invalid event time."
            }

        if start_time < event_end and end_time > event_start:
            conflicts.append(event)

    return {
        "status": "success",
        "available": len(conflicts) == 0,
        "conflicts": conflicts
    }




def evaluate_reschedule(
    calendar: dict,
    day: str,
    start: str,
    end: str
) -> dict:
    """
    Evaluate whether flexible events can be moved to make
    a requested time slot available.

    This tool only suggests changes. It does not modify
    the original calendar.
    """
    from datetime import datetime, timedelta

    availability = check_availability(calendar, day, start, end)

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

            result = check_availability(
                calendar, day, candidate_start_str, candidate_end_str
            )

            if result["status"] != "success":
                return result

            other_conflicts = [
                item for item in result["conflicts"]
                if item is not event
            ]

            overlaps_reserved = any(
                candidate < reserved_end
                and candidate_end > reserved_start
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
