# TimePilot AI

**AI Agents Course | Milestone 2 — LangGraph Agent Implementation**

**Team Members:** Heba Azaiza, Sirin Suleiman  
**Program:** B.Sc. Information Systems

TimePilot AI is a weekly scheduling agent prototype that helps users manage calendar events, check availability, identify scheduling conflicts, suggest rescheduling options, and apply changes only after explicit user approval.

The project demonstrates the development of a structured scheduling agent, progressing from a deterministic tool-based workflow in Milestone 1 to a stateful LangGraph workflow in Milestone 2.

---

## 1. Project Overview

TimePilot AI is developed as part of the AI Agents course in the B.Sc. Information Systems program.

The project focuses on building a scheduling assistant that coordinates multiple tools, manages execution state, handles incomplete information, and responds safely to errors.

### Milestone 1 — Tool-Based Agent

The first milestone established the foundation of the system:

- Four scheduling tools with structured inputs and outputs.
- JSON Schema contracts and runtime validation.
- Session state management.
- Scheduling conflict detection and rescheduling suggestions.
- Explicit approval before calendar modifications.
- Error handling, retries, and cooperative timeouts.
- Execution traces and context comparison.

### Milestone 2 — LangGraph Workflow

The second milestone extends the project using LangGraph to introduce explicit workflow orchestration, conditional routing, checkpointing, and human-in-the-loop interactions.

The LangGraph implementation includes:

- A `StateGraph` with a typed agent state.
- Nodes representing scheduling operations and decisions.
- Conditional edges for controlling execution flow.
- Integration with the existing validated scheduling tools.
- Step-budget enforcement and controlled stopping.
- Interrupt and resume for missing scheduling information.
- Human approval before applying calendar changes.
- Retry handling for temporary tool failures.
- Checkpoint-based state persistence and isolated conversations.
- Execution traces for successful and exceptional paths.
- Deterministic mock routing by default, with optional live Gemini routing.

**Implementation scope:** The LangGraph workflow includes a `model_decision` node supporting two modes: a deterministic mock (default) and an optional live Gemini model. In live mode, Gemini chooses from a restricted set of permitted next actions based on the tool result. Step limits, retry limits, and approval requirements remain enforced by application logic. If the Gemini call fails or produces an invalid decision, the workflow falls back to deterministic routing. This is bounded model-assisted routing, not unrestricted autonomous planning or tool selection.

---

## 2. Main Features

- Load and validate a weekly calendar from a local JSON file.
- Check availability and detect scheduling conflicts.
- Suggest alternative time slots for flexible events.
- Protect fixed calendar events from unauthorized rescheduling.
- Require explicit user approval before saving changes.
- Validate tool inputs and outputs using JSON Schema.
- Maintain independent session and conversation states.
- Pause execution when required scheduling information is missing.
- Resume execution after receiving the missing information.
- Retry eligible operations after temporary failures.
- Enforce an execution step budget.
- Stop safely when execution cannot continue.
- Record execution traces and state transitions.
- Run automated tests in both local and Google Colab environments.
- Optionally demonstrate live Gemini decisions within the LangGraph workflow.

---

## 3. Scheduling Tools

The project implements four scheduling tools in `src/tools.py`.

| Tool | Purpose |
|---|---|
| `read_week_calendar` | Loads and validates a weekly calendar from JSON. |
| `check_availability` | Checks whether a requested time slot is available and identifies conflicts. |
| `evaluate_reschedule` | Evaluates possible alternatives for rescheduling an event without modifying the calendar. |
| `save_calendar_changes` | Applies an approved scheduling change while enforcing calendar constraints. |

All four tools return structured, JSON-serializable dictionaries.

### Tool Contracts and Runtime Validation

The project uses explicit contracts to ensure consistent communication between the agent and its tools.

- `src/tool_contracts.py` defines JSON Schema input and output contracts, including tool descriptions, permissions, retry policies, and timeout metadata.
- `src/validated_tools.py` provides the `invoke_tool()` interface and validates inputs before tool execution and outputs afterward.
- Invalid inputs and outputs produce structured error responses.
- Calendar modifications require approval.
- The original agent in `src/agent.py` implements session-specific, plan-bound approval using `plan_id` and `approval_token`.
- The LangGraph workflow in `src/langgraph_agent.py` implements an interrupt-based approval step before calling the save tool.

The two implementations demonstrate different approaches to controlling agent behavior while reusing the existing scheduling tools.

---

## 4. LangGraph Architecture

The Milestone 2 workflow is implemented in:

`src/langgraph_agent.py`

The agent uses LangGraph's `StateGraph` to coordinate scheduling operations and manage execution state.

### State Management

The workflow uses a typed state structure containing information such as:

- Calendar data and file path.
- Requested scheduling action.
- Selected day and time range.
- Current execution status.
- Tool results.
- Number of execution steps.
- Maximum allowed steps.
- Availability-check attempts.
- Proposed scheduling changes.

LangGraph's checkpointing mechanism preserves conversation state and supports resuming interrupted executions.

**Reducer design decision:** The current LangGraph workflow executes nodes sequentially and updates state fields by replacing their values. It does not accumulate message histories or tool-result lists, and no parallel branches write to the same state field. Therefore, custom reducers are not required for the current implementation.

### Workflow Nodes

The graph includes the following main operations:

1. **Load Calendar** — Reads the weekly calendar.
2. **Check Information** — Verifies that the required scheduling details are available.
3. **Check Availability** — Checks the requested time slot.
4. **Model Decision** — Uses deterministic mock routing by default, or optional live Gemini routing among permitted next actions. Safety-critical constraints remain enforced in code.
5. **Evaluate Reschedule** — Evaluates alternative scheduling options when necessary.
6. **Request Approval** — Pauses execution to obtain user approval.
7. **Save Calendar Changes** — Applies an approved change.
8. **Step Limit Reached** — Handles budget exhaustion safely.
9. **Finish** — Completes execution with the appropriate status.

Conditional routing determines which node executes next.

### Interrupt and Resume

The workflow can pause when scheduling information is missing.

LangGraph's `interrupt()` mechanism requests the missing information, while `Command(resume=...)` allows execution to continue from the saved checkpoint.

The approval workflow also uses an interrupt to ensure that calendar changes are not saved before the user approves them.

### Step Budget and Retry

The graph tracks execution steps and checks the available budget before proceeding through relevant operations.

When the configured limit is reached, execution stops with a controlled status rather than continuing indefinitely.

Temporary tool failures can trigger a retry when the operation and remaining execution budget allow it.

### LangGraph Diagram

[View the LangGraph Workflow Diagram](docs/langgraph_diagram.md)

The diagram documents the workflow nodes, conditional branches, interrupt/resume paths, retry handling, step-budget checks, approval decisions, and completion paths. The graph structure is shared by the mock and optional Gemini modes.

---

## 5. Google Colab Demonstration

The project includes executable Google Colab notebooks for both milestones.

### Milestone 2 — LangGraph Demo

**[Open TimePilot AI — Milestone 2 in Google Colab](https://colab.research.google.com/github/HebaAzaiza/TimePilot-AI/blob/main/TimePilot_AI_Milestone2_Demo.ipynb)**

The Milestone 2 notebook demonstrates:

1. Cloning the GitHub repository.
2. Installing the project dependencies.
3. Running the complete automated test suite.
4. Generating LangGraph execution traces.
5. Displaying recorded workflow transitions.
6. Rendering the actual LangGraph diagram from the implemented `StateGraph`.
7. Optionally running a live Gemini decision inside the existing LangGraph `model_decision` node.

**Default reproducible mode:** `RUN_GEMINI_DEMO = False`. The baseline tests, traces, and graph rendering use deterministic mock routing and do not require an API key.

**Optional live Gemini demonstration:** To enable it, create a Google Colab Secret named `GEMINI_API_KEY`, grant notebook access to that Secret, set `RUN_GEMINI_DEMO = True` in the optional demonstration cell, and run the two optional demonstration cells in order. The notebook obtains the key from Colab Secrets; never paste the key into source code or commit it to GitHub. The demonstration reports whether a live Gemini response was confirmed. A deterministic fallback is **not** evidence of a successful live-model call.

To reproduce the default demonstration:

1. Open the notebook using the link above.
2. Confirm `RUN_GEMINI_DEMO = False`.
3. Select **Runtime → Run all**.
4. Wait for dependency installation and test execution to finish.
5. Review the test results, execution traces, and graph diagram.

The default demonstration uses local sample data and does not require an external calendar service or an API key. The optional live mode requires a valid Gemini API key and network access, and may incur provider usage charges.

### Milestone 1 — Original Agent Demo

[Open TimePilot AI — Milestone 1 in Google Colab](https://colab.research.google.com/github/HebaAzaiza/TimePilot-AI/blob/main/TimePilot_AI_Milestone1_Demo.ipynb)

The original notebook demonstrates the deterministic agent, scheduling tools, context comparison, and initial execution traces.

---

## 6. Installation and Local Execution

### Clone the Repository

```bash
git clone https://github.com/HebaAzaiza/TimePilot-AI.git
cd TimePilot-AI
```

### Install Dependencies

On Windows:

```bash
py -m pip install -r requirements.txt
```

On Linux or Google Colab:

```bash
python -m pip install -r requirements.txt
```

Dependencies, including the optional Gemini SDK (`google-genai`), are version-pinned in `requirements.txt` to support reproducible execution. Gemini mode is disabled by default.

### Run Automated Tests

On Windows:

```bash
py -m pytest tests/ -q
```

On Linux or Google Colab:

```bash
python -m pytest tests/ -q
```

### Generate LangGraph Traces

On Windows:

```bash
py generate_traces.py
```

On Linux or Google Colab:

```bash
python generate_traces.py
```

The generated execution traces are written to:

- `docs/langgraph_traces.txt` — Combined execution traces.
- `docs/langgraph_paths/` — Individual execution traces for each demonstration path.

---

## 7. Automated Testing and Results

The project includes automated tests for scheduling tools, agent behavior, state management, runtime validation, error handling, and LangGraph execution.

### Verified Milestone 2 Results

**78 tests passed successfully in the deterministic mock configuration.**

The complete test suite was executed successfully in:

- The local Windows development environment.
- Google Colab using the repository dependencies.

The latest reported Google Colab run completed with:

```text
78 passed in 3.45s
```

Separately, an optional live Gemini demonstration completed successfully, with the notebook reporting `LIVE GEMINI RESPONSE CONFIRMED`. This is a single demonstrated live path; the 78 automated tests do not establish coverage of the live API mode.

### LangGraph Test Scenarios

The LangGraph tests cover the required workflow behaviors:

| Scenario | Expected Behavior |
|---|---|
| Successful execution | The graph completes a valid scheduling request. |
| Missing information | Execution pauses and resumes after receiving the missing fields. |
| Temporary tool failure | The graph retries an eligible operation or stops safely. |
| Step-budget limit | Execution stops when the configured budget is exhausted. |
| User approval | Calendar changes are saved only after approval. |
| User rejection | The proposed change is not saved. |
| Isolated conversations | Different thread IDs maintain separate checkpoint states. |

These scenarios demonstrate controlled execution, state preservation, and safe tool usage.

---

## 8. Execution Traces and Checkpointing

LangGraph execution traces are generated using the `generate_traces.py` script.

**[View LangGraph Execution Traces](docs/langgraph_traces.txt)**

**Individual execution traces:**

- [Path 1 — Successful Execution](docs/langgraph_paths/path1_success.txt)
- [Path 2 — Interrupt and Resume](docs/langgraph_paths/path2_interrupt_resume.txt)
- [Path 3 — Step-Budget Limit](docs/langgraph_paths/path3_step_limit.txt)
- [Path 4 — Temporary Failure and Retry](docs/langgraph_paths/path4_retry.txt)
- [Path 5 — Isolated Conversations](docs/langgraph_paths/path5_isolated_threads.txt)

The trace demonstration includes:

### Path 1 — Successful Execution

The agent loads the calendar, verifies the required information, checks availability, and completes successfully.

### Path 2 — Interrupt and Resume

The agent detects missing scheduling information, pauses execution, receives the missing values, and resumes from the saved state.

### Path 3 — Step-Budget Limit

The graph reaches the configured step limit and terminates with a controlled status.

### Path 4 — Temporary Failure and Retry

A simulated temporary failure occurs during availability checking. The graph retries the operation and completes successfully.

### Path 5 — Isolated Conversations

Two conversations using separate `thread_id` values execute independently and preserve their own state.

The latest verified Google Colab demonstration generated **41 trace entries**. The count may change if the trace-generation script is updated. These baseline traces use the deterministic mock mode; the optional live Gemini demonstration is separate.

---

## 9. Comparison with Lesson 4 – State Machine vs. LangGraph

In Lesson 4, the agent workflow was managed through a procedural state machine, where transitions, retries, and stopping conditions were controlled directly by the application logic.

In Milestone 2, the same workflow was reorganized using LangGraph's `StateGraph`, with dedicated nodes, shared typed state, and conditional edges.

**What became simpler:** The workflow is easier to visualize, inspect, and test. Checkpointing, interruption, and resumption are managed through LangGraph mechanisms.

**What became more complex:** The implementation requires explicit state definitions, routing functions, step-budget management, and careful coordination between nodes.

The `model_decision` node uses deterministic mock routing by default and optionally supports a live Gemini model. This extends the Lesson 4 procedural workflow with bounded model-assisted decisions while preserving explicit graph transitions, controlled execution, and human approval.

---

## 10. Project Structure

```text
TimePilot-AI/
├── README.md
├── requirements.txt
├── TimePilot_AI_Milestone1_Demo.ipynb
├── TimePilot_AI_Milestone2_Demo.ipynb
├── generate_traces.py
│
├── data/
│   └── sample_calendar.json
│
├── src/
│   ├── tools.py
│   ├── state.py
│   ├── agent.py
│   ├── langgraph_agent.py
│   ├── tool_contracts.py
│   └── validated_tools.py
│
├── tests/
│   ├── test_tools.py
│   ├── test_state.py
│   ├── test_agent.py
│   ├── test_timeout_retry.py
│   ├── test_tool_contracts.py
│   ├── test_runtime_contracts.py
│   ├── test_langgraph_agent.py
│   ├── test_langgraph_approval.py
│   └── test_model_decision.py
│
└── docs/
    ├── milestone1_report.md
    ├── ai_usage.md
    ├── context_comparison.json
    ├── milestone2_progress_report.md
    ├── langgraph_diagram.md
    ├── langgraph_traces.txt
    ├── langgraph_paths/
    │   ├── path1_success.txt
    │   ├── path2_interrupt_resume.txt
    │   ├── path3_step_limit.txt
    │   ├── path4_retry.txt
    │   └── path5_isolated_threads.txt
    └── traces/
        ├── success_trace.json
        └── failure_trace.json
```

---

## 11. Safety and Limitations

The prototype includes several safeguards:

- Fixed calendar events are protected against rescheduling.
- Calendar changes require explicit approval.
- Tool inputs and outputs are validated using JSON Schema.
- Eligible read-only operations may be retried after temporary failures.
- Execution is constrained by step budgets and controlled stopping conditions.
- LangGraph interruptions preserve state for later resumption.
- Separate thread IDs support isolated workflow state.
- In optional Gemini mode, model decisions are restricted to permitted routing actions; the model cannot directly invoke calendar-saving tools.

### Current Limitations

- Live Gemini integration is optional and limited to bounded routing decisions. The system does not yet support unrestricted LLM planning or autonomous tool selection; the default demonstration remains deterministic.
- Live API availability and response quality depend on an external service; API failures or invalid decisions trigger a deterministic fallback.
- The demonstration uses local JSON calendar data rather than a live calendar API.
- The original agent's plan-bound approval mechanism and the LangGraph interrupt-based approval flow are separate implementations.
- Approved calendar updates operate on prototype state and are not automatically synchronized with an external calendar service.
- Checkpointing currently uses an in-memory mechanism and does not provide durable persistence across process restarts.
- Cooperative timeouts do not forcibly interrupt arbitrary blocking operations.
- Additional evaluation and real-world integration would be needed before production deployment.

---

## 12. Documentation

The repository contains the following supporting materials:

| File | Description |
|---|---|
| `docs/milestone1_report.md` | Milestone 1 implementation report. |
| `docs/ai_usage.md` | AI usage disclosure for Milestones 1 and 2. |
| `docs/milestone2_progress_report.md` | Milestone 2 progress, risks, testing, and team contributions. |
| `docs/context_comparison.json` | Full-versus-reduced context comparison. |
| `docs/traces/` | Original Milestone 1 execution traces. |
| `docs/langgraph_diagram.md` | LangGraph workflow diagram. |
| `docs/langgraph_traces.txt` | Recorded LangGraph execution traces. |
| `docs/langgraph_paths/` | Individual LangGraph traces for all five demonstration paths. |
| `generate_traces.py` | Reproducible trace-generation script. |
| `TimePilot_AI_Milestone2_Demo.ipynb` | Google Colab reproducibility notebook, including an optional Gemini demo. |

---

## 13. Development Status

**Milestone 1:** Completed — deterministic scheduling agent, tool contracts, runtime validation, session management, and execution traces.

**Milestone 2:** LangGraph workflow implemented and tested — including deterministic mock routing, optional live Gemini integration, conditional transitions, interrupt/resume, checkpointing, retries, step-budget control, approval handling, and reproducible execution. The automated test suite passed 78 tests in mock mode, and a separate live Gemini demonstration was successfully verified.

Future development may include more advanced LLM planning, retrieval capabilities, systematic evaluation, improved user interaction, and integration with external calendar services.

---

## Team

**Heba Azaiza**  
**Sirin Suleiman**

B.Sc. Information Systems — AI Agents Course
