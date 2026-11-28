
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
