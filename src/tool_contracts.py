"""Machine-readable JSON Schema contracts for the four TimePilot tools.

These contracts describe public tool inputs and success/error responses.
The scheduling implementations remain in tools.py. JSON Schema validation
is performed by tests and can be applied at graph/tool-call boundaries.
"""

TIME = {"type": "string", "pattern": r"^([01][0-9]|2[0-3]):[0-5][0-9]$"}
DAY = {"type": "string", "enum": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]}
EVENT = {"type": "object", "additionalProperties": True}
CALENDAR = {"type": "object", "required": ["events"], "properties": {"events": {"type": "array", "items": EVENT}}, "additionalProperties": True}

def obj(properties, required):
    return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}

ERROR = obj({"status": {"const": "error"}, "error_type": {"type": "string"}, "message": {"type": "string"}, "retryable": {"type": "boolean"}, "attempts": {"type": "integer", "minimum": 1}}, ["status", "error_type", "message"])

def success(properties, required):
    return obj({"status": {"const": "success"}, **properties}, ["status", *required])

SUGGESTION = obj({"event_id": {}, "title": {}, "day": DAY, "old_start": TIME, "old_end": TIME, "new_start": TIME, "new_end": TIME}, ["event_id", "title", "day", "old_start", "old_end", "new_start", "new_end"])

TOOL_CONTRACTS = {
    "read_week_calendar": {
        "description": "Read a local JSON calendar; no mutation.",
        "input_schema": obj({"file_path": {"type": "string", "minLength": 1}}, ["file_path"]),
        "output_schema": {"oneOf": [success({"calendar": CALENDAR}, ["calendar"]), ERROR]},
        "permission": "read_only", "retry": "one retry on transient read OSError", "timeout_seconds": 5,
    },
    "check_availability": {
        "description": "Check conflicts for a weekday and time interval; no mutation.",
        "input_schema": obj({"calendar": CALENDAR, "day": DAY, "start": TIME, "end": TIME}, ["calendar", "day", "start", "end"]),
        "output_schema": {"oneOf": [success({"available": {"type": "boolean"}, "conflicts": {"type": "array", "items": EVENT}}, ["available", "conflicts"]), ERROR]},
        "permission": "read_only", "retry": "one retry on transient OSError", "timeout_seconds": 5,
    },
    "evaluate_reschedule": {
        "description": "Evaluate possible moves; does not change calendar.",
        "input_schema": obj({"calendar": CALENDAR, "day": DAY, "start": TIME, "end": TIME}, ["calendar", "day", "start", "end"]),
        "output_schema": {"oneOf": [success({"possible": {"type": "boolean"}, "message": {"type": "string"}, "suggestions": {"type": "array", "items": SUGGESTION}}, ["possible", "message", "suggestions"]), ERROR]},
        "permission": "read_only", "retry": "one retry on transient OSError", "timeout_seconds": 5,
    },
    "save_calendar_changes": {
        "description": "Apply one approved move to a deep copy; never writes to disk.",
        "input_schema": obj({"calendar": CALENDAR, "event_id": {"oneOf": [{"type": "string", "minLength": 1}, {"type": "integer"}]}, "new_day": DAY, "new_start": TIME, "new_end": TIME, "user_approved": {"type": "boolean", "const": True}}, ["calendar", "event_id", "new_day", "new_start", "new_end", "user_approved"]),
        "output_schema": {"oneOf": [success({"message": {"type": "string"}, "calendar": CALENDAR}, ["message", "calendar"]), ERROR]},
        "permission": "explicit_user_approval_required", "retry": "no automatic retry", "timeout_seconds": 5,
    },
}
