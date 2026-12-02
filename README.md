
# TimePilot AI

An AI-assisted weekly scheduling agent that helps users manage calendar events, check availability, suggest rescheduling options, and apply changes only with explicit user approval.

## Project Overview

TimePilot AI is a final-year Information Systems project developed as part of the AI Agents course.

The current milestone demonstrates a deterministic mock-agent workflow, tool execution, state management, error handling, and execution traces.

## Main Features

- Read and validate a weekly calendar from JSON.
- Check availability and detect scheduling conflicts.
- Suggest rescheduling of flexible events.
- Protect fixed events from unauthorized changes.
- Save calendar changes only after explicit approval.
- Maintain isolated calendar states for separate sessions.
- Record agent execution traces and handle errors.
- Compare full conversation history with reduced context.

## Tools

The project implements four tools in `src/tools.py`:

1. `read_week_calendar`
2. `check_availability`
3. `evaluate_reschedule`
4. `save_calendar_changes`

## Run in Google Colab

[Open TimePilot AI Milestone 1 Demo in Google Colab](https://colab.research.google.com/github/HebaAzaiza/TimePilot-AI/blob/main/TimePilot_AI_Milestone1_Demo.ipynb)

Open the notebook and run the cells in order.

The demonstration uses a local sample calendar and does not require an API key.

## Run Tests

Clone the repository:

```bash
git clone https://github.com/HebaAzaiza/TimePilot-AI.git
cd TimePilot-AI
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run all tests:

```bash
python -m pytest tests/ -v
```

At the time of preparation, 27 automated tests passed.

## Project Structure

- `src/tools.py` — Calendar tools
- `src/state.py` — Session state management
- `src/agent.py` — Agent workflow and execution traces
- `tests/` — Automated tests
- `data/sample_calendar.json` — Sample calendar
- `docs/` — Project documentation and demonstration results
- `TimePilot_AI_Milestone1_Demo.ipynb` — Complete Google Colab demonstration for Milestone 1

## Safety and Limitations

- Fixed calendar events cannot be rescheduled.
- Calendar changes require explicit user approval.
- Sessions maintain separate calendar states.
- The current agent uses deterministic decision logic rather than a live LLM.
- This milestone uses local demonstration data, not a live calendar service.
