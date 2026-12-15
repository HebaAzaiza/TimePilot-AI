# TimePilot AI — Milestone 2 Progress Report

**Project:** TimePilot AI — Adaptive Weekly Rescheduling Agent  
**Course:** AI Agents  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 15, 2026

### 1. Proposal vs. Implementation

TimePilot AI was proposed as a single-agent system that helps students adjust weekly schedules while respecting fixed events, deadlines, availability constraints, and user approval.

Milestone 1 established four scheduling tools, JSON Schema contracts, runtime validation, session management, error handling, and plan-bound approval controls.

In Milestone 2, we implemented a LangGraph `StateGraph` with typed state, conditional routing, checkpointing through `MemorySaver`, step-budget enforcement, `interrupt` / `Command(resume)`, controlled retries, and an approval-gated save operation. The workflow integrates all four scheduling tools.

The graph now includes a `model_decision` node that acts as a **deterministic mock model**. It examines the availability tool's result and chooses whether to finish, retry a temporary failure, evaluate a scheduling conflict, or stop when the step budget is exhausted. This demonstrates a model–tool decision loop without claiming live LLM integration. A live LLM-driven decision loop remains future work.

### 2. Milestone 1 Feedback

Our proposal was approved with a grade of **90/100**. The lecturer highlighted approval-token protection, fixed-event safeguards, and the inclusion of impossible-request and prompt-injection scenarios.

Three improvements were recommended:

- Define precise initial calendars and expected outcomes, including dates and times.
- Add an explicit unauthorized-action test involving a fixed event.
- Clarify how the model chooses between direct scheduling, moving, and splitting tasks, including the reasoning behind each choice.

The implementation includes fixed-event protection and automated workflow tests. Full verification of the lecturer's specific scenarios and richer decisions between direct scheduling, moving, and splitting tasks remains outstanding.

### 3. Tool and Component Status

| Tool / component | Status | Notes |
|---|---|---|
| `read_week_calendar` | Implemented and tested | Reads the local JSON calendar. |
| `check_availability` | Implemented and tested | Checks requested time slots and reports conflicts. |
| `evaluate_reschedule` | Implemented and tested | Evaluates rescheduling options using deterministic logic. |
| `save_calendar_changes` | Implemented and tested | Calendar modifications are gated by explicit approval. |
| `model_decision` | Implemented as a deterministic mock | Routes based on tool results, retry eligibility, conflict status, and step budget. |
| Live LLM integration | Not implemented | Planned enhancement; not required to run the current demo. |
| External calendar integration | Not implemented | Current demonstration uses local JSON data. |
| Persistent external checkpoint storage | Not implemented | Current LangGraph workflow uses in-memory `MemorySaver`. |

### 4. Testing and Success Metrics

The project currently has **78 passing automated tests**, verified locally and in Google Colab. The latest Colab run reported **78 passed in 2.03s**, and the trace generator produced **41 trace entries**.

The demonstrated LangGraph paths include:

1. **Success:** a valid availability request completes successfully.
2. **Missing information:** the workflow interrupts for missing scheduling fields and continues after `Command(resume)`.
3. **Step-budget limit:** the workflow stops safely when the configured budget is reached.
4. **Temporary tool failure:** the mock model selects a controlled retry and the workflow recovers.

Additional tests cover approval and rejection, the `model_decision` routing logic, and isolated conversation states using distinct `thread_id` values.

The original proposal defined a target of **100% success across seven predefined scenarios**, with no constraint violations or unauthorized saves. This remains the scenario-based evaluation target. Passing the automated test suite does not, by itself, establish that all seven original scenarios have been evaluated exactly as proposed.

### 5. Remaining Work and Risks

For Lessons 6–9, planned work includes systematic scenario-based evaluation, improving decision quality and explaining scheduling choices, considering retrieval where relevant, and improving deployment readiness. Structured parsing and validation will continue to be refined as needed. A multi-agent architecture is not currently planned because the approved design uses one agent.

Key remaining risks are the absence of live LLM-driven decision-making, incomplete verification against all seven original scenarios, limited support for explaining choices among direct scheduling, moving, and splitting, and reliance on local JSON calendar data and in-memory checkpointing rather than durable external integrations.

### 6. Team Contributions

| Team member | Contribution documented for this milestone |
|---|---|
| **Heba Azaiza** | Led technical implementation, integration, testing, and documentation. |
| **Sirin Suleiman** | Participated in the project's development process as a team member. Specific responsibilities should be confirmed before final submission. |

Both students are responsible for understanding the system, its design decisions, and the submitted deliverables.

**Submission note:** Replace the generic description of Sirin's contribution with her actual work before submitting. The final repository commit hash should also be recorded in the submission materials after the last push.
