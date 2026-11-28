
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
