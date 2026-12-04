# TimePilot AI

**Milestone 1 – AI Agents Course**

**Team Members:** Heba Azaiza, Sirin Suleiman

TimePilot AI is a weekly scheduling agent prototype that helps users manage calendar events, check availability, suggest rescheduling options, and apply changes only with explicit user approval.

## Project Overview

TimePilot AI is developed as part of the AI Agents course in the B.Sc. Information Systems program.

Milestone 1 demonstrates a deterministic mock-agent workflow, structured tool execution, session state management, error handling, timeout and retry policies, context comparison, and execution traces.

The current implementation uses rule-based decision logic rather than a live Large Language Model (LLM).

## Main Features

- Read and validate a weekly calendar from a local JSON file.
- Check availability and detect scheduling conflicts.
- Suggest alternative time slots for flexible events.
- Protect fixed events from rescheduling.
- Apply calendar changes only after explicit plan-bound user approval (`plan_id` + `approval_token`).
- Maintain isolated calendar states and histories across sessions.
- Handle invalid inputs and temporary tool failures.
- Apply controlled retries to read-only operations.
- Detect execution time-budget violations using cooperative timeouts.
- Record agent execution traces and stop safely.
- Compare full conversation context with reduced context.

## Tools

The project implements four tools in `src/tools.py`:

1. `read_week_calendar` – Loads and validates a weekly calendar from JSON.
2. `check_availability` – Checks availability and identifies scheduling conflicts.
3. `evaluate_reschedule` – Suggests alternative time slots without modifying the calendar.
4. `save_calendar_changes` – Applies an approved change while protecting fixed events and preventing conflicts.

All tools return structured, JSON-serializable dictionaries.

### Error Handling, Retry, and Timeout

- Invalid inputs return structured errors with an appropriate `error_type`.
- Temporary `OSError` failures in read-only operations are retried at most once.
- Mutating operations are not automatically retried to avoid duplicate changes.
- A configurable 5-second cooperative timeout budget is used to detect excessive execution time.
- Timeout failures return a structured `TIMEOUT` error.

**Timeout limitation:** Cooperative timeouts check elapsed time during execution. They do not forcibly interrupt blocked file reads or arbitrary blocking operations.

## Run in Google Colab

[Open TimePilot AI Milestone 1 Demo in Google Colab](https://colab.research.google.com/github/HebaAzaiza/TimePilot-AI/blob/main/TimePilot_AI_Milestone1_Demo.ipynb)

Open the notebook and select **Runtime → Run all** to execute the demonstration.

The notebook uses a local sample calendar and does not require an API key.

## Run Locally

Clone the repository:

```bash
git clone https://github.com/HebaAzaiza/TimePilot-AI.git
cd TimePilot-AI
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run all automated tests:

```bash
python -m pytest tests/ -v
```

### Test Results

The latest clean Google Colab run completed successfully: **44 automated tests passed**.

Run `python -m pytest tests/ -v` to reproduce the test results.

The test suite includes:

- 19 scheduling tool tests.
- 16 agent workflow tests (including 8 plan-bound approval tests).
- 3 state management tests.
- 6 timeout and retry tests.

The notebook also verifies the full-versus-reduced context comparison and two execution traces:

- **Success trace:** `approval_required`, 2 steps.
- **Failure trace:** `error`, 1 step.

Both trace checks passed.

## Project Structure

```text
TimePilot-AI/
├── README.md
├── requirements.txt
├── TimePilot_AI_Milestone1_Demo.ipynb
├── data/
│   └── sample_calendar.json
├── src/
│   ├── tools.py
│   ├── state.py
│   └── agent.py
├── tests/
│   ├── test_tools.py
│   ├── test_state.py
│   ├── test_agent.py
│   └── test_timeout_retry.py
└── docs/
    ├── milestone1_report.md
    ├── ai_usage.md
    ├── context_comparison.json
    └── traces/
        ├── success_trace.json
        └── failure_trace.json
```

## Safety and Limitations

- Fixed calendar events cannot be rescheduled.
- Calendar changes require explicit user approval.
- The agent enforces plan-bound approval using a session-specific `plan_id` and `approval_token` before applying calendar changes. The lower-level save tool retains a boolean approval parameter.
- Approved changes update the in-memory session state and are not automatically written back to the JSON file.
- Sessions maintain separate calendar states and histories.
- The agent uses deterministic decision rules rather than an active LLM.
- The timeout mechanism is cooperative and does not forcibly interrupt blocking operations.
- This milestone uses local demonstration data rather than a live calendar service.

## Documentation

Additional documentation is available in the `docs/` directory:

- `milestone1_report.md` – Milestone 1 implementation report.
- `ai_usage.md` – AI usage disclosure.
- `context_comparison.json` – Full and reduced context comparison.
- `traces/` – Recorded successful and failed execution traces.

### Plan-bound approval example

The agent returns `plan_id` and `approval_token` when `reschedule` produces suggestions.
The caller must show the suggestion to the user and obtain explicit consent before
sending `apply_change` with `user_approved=True`, both identifiers, and the exact
proposed `event_id`, `new_day`, `new_start`, and `new_end`. Tokens are scoped to
a single session, replaced by a newer proposal, and invalidated after a calendar update.
The token is a local prototype capability, not user authentication. Do not print
or commit actual runtime tokens. The lower-level save tool retains a boolean
approval parameter; the agent enforces the plan binding.
