"""Validate machine-readable tool contracts against representative tool results."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import jsonschema
from tool_contracts import TOOL_CONTRACTS
from tools import check_availability, evaluate_reschedule, save_calendar_changes, read_week_calendar

CAL = {"events": [{"id": 1, "title": "Study", "day": "Monday", "start": "10:00", "end": "11:00", "fixed": False}]}

def test_contract_schemas_valid():
    assert len(TOOL_CONTRACTS) == 4
    for contract in TOOL_CONTRACTS.values():
        jsonschema.Draft202012Validator.check_schema(contract["input_schema"])
        jsonschema.Draft202012Validator.check_schema(contract["output_schema"])
        assert contract["description"] and contract["permission"] and contract["retry"]

def test_availability_contract():
    c = TOOL_CONTRACTS["check_availability"]
    args = {"calendar": CAL, "day": "Monday", "start": "10:00", "end": "11:00"}
    jsonschema.validate(args, c["input_schema"])
    jsonschema.validate(check_availability(**args), c["output_schema"])

def test_reschedule_contract():
    c = TOOL_CONTRACTS["evaluate_reschedule"]
    args = {"calendar": CAL, "day": "Monday", "start": "10:00", "end": "11:00"}
    jsonschema.validate(args, c["input_schema"])
    jsonschema.validate(evaluate_reschedule(**args), c["output_schema"])

def test_save_contract():
    c = TOOL_CONTRACTS["save_calendar_changes"]
    args = {"calendar": CAL, "event_id": 1, "new_day": "Tuesday", "new_start": "12:00", "new_end": "13:00", "user_approved": True}
    jsonschema.validate(args, c["input_schema"])
    jsonschema.validate(save_calendar_changes(**args), c["output_schema"])
    jsonschema.validate(save_calendar_changes(CAL, 1, "Tuesday", "12:00", "13:00", False), c["output_schema"])

def test_read_contract(tmp_path):
    import json
    file = tmp_path / "calendar.json"
    file.write_text(json.dumps(CAL))
    c = TOOL_CONTRACTS["read_week_calendar"]
    jsonschema.validate({"file_path": str(file)}, c["input_schema"])
    jsonschema.validate(read_week_calendar(str(file)), c["output_schema"])

def test_reject_bad_input():
    import pytest
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({"calendar": CAL, "day": "Monday", "start": "25:00", "end": "11:00"}, TOOL_CONTRACTS["check_availability"]["input_schema"])
