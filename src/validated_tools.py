"""Runtime JSON Schema validation at the TimePilot agent/tool boundary.

Original scheduling functions in tools.py remain unchanged.
"""
from pathlib import Path
from jsonschema import Draft202012Validator
from src import tools
from src.tool_contracts import TOOL_CONTRACTS


def invoke_tool(name, **kwargs):
    """Validate arguments, execute an approved tool, and validate its response."""
    if name not in TOOL_CONTRACTS:
        return {"status": "error", "error_type": "UNKNOWN_TOOL", "message": "Unknown tool."}
    contract = TOOL_CONTRACTS[name]
    args = dict(kwargs)
    if name == "read_week_calendar" and isinstance(args.get("file_path"), Path):
        args["file_path"] = str(args["file_path"])
    # Preserve the existing explicit-approval response, without executing a write.
    if name == "save_calendar_changes" and args.get("user_approved") is not True:
        return {"status": "error", "error_type": "APPROVAL_REQUIRED", "message": "User approval is required."}
    errors = list(Draft202012Validator(contract["input_schema"]).iter_errors(args))
    if errors:
        return {"status": "error", "error_type": "INVALID_INPUT", "message": "Tool input violates its JSON Schema contract."}
    result = getattr(tools, name)(**args)
    if not Draft202012Validator(contract["output_schema"]).is_valid(result):
        return {"status": "error", "error_type": "INVALID_OUTPUT", "message": "Tool output violates its JSON Schema contract."}
    return result


def read_week_calendar(file_path):
    return invoke_tool("read_week_calendar", file_path=file_path)


def check_availability(calendar, day, start, end):
    return invoke_tool("check_availability", calendar=calendar, day=day, start=start, end=end)


def evaluate_reschedule(calendar, day, start, end):
    return invoke_tool("evaluate_reschedule", calendar=calendar, day=day, start=start, end=end)


def save_calendar_changes(calendar, event_id, new_day, new_start, new_end, user_approved=False):
    return invoke_tool("save_calendar_changes", calendar=calendar, event_id=event_id, new_day=new_day, new_start=new_start, new_end=new_end, user_approved=user_approved)
