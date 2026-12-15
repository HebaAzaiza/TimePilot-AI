# TimePilot AI — Milestone 2 Progress Report

**Project:** TimePilot AI — Adaptive Weekly Rescheduling Agent  
**Course:** AI Agents  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 15, 2026

### 1. Proposal vs. Implementation

TimePilot AI was proposed as a single-agent system that helps students adjust weekly schedules while respecting fixed events, deadlines, availability constraints, and user approval.

Milestone 1 established four scheduling tools, JSON Schema contracts, runtime validation, session management, error handling, and plan-bound approval controls.

In Milestone 2, we implemented a LangGraph `StateGraph` with typed state, conditional routing, checkpointing, step-budget enforcement, interrupt/resume, controlled retries, and an approval-gated save operation. The workflow integrates all four scheduling tools.

The current implementation uses deterministic decisions rather than a live LLM-driven tool-selection loop.

### 2. Milestone 1 Feedback

Our proposal was approved with a grade of **90/100**. The lecturer highlighted approval-token protection, fixed-event safeguards, and the inclusion of impossible-request and prompt-injection scenarios.

Three improvements were recommended:

- Define precise initial calendars and expected outcomes, including dates and times.
- Add an explicit unauthorized-action test involving a fixed event.
- Clarify how the model chooses between direct scheduling, moving, and splitting tasks, including the reasoning behind each choice.

The implementation includes fixed-event protection and automated workflow tests. Full coverage of the lecturer's specific test scenarios and model-based decision-making remains subject to further verification.

### 3. Tool Status

| Tool | Status |
|---|---|
| `read_week_calendar` | Implemented and tested |
| `check_availability` | Implemented and tested |
| `evaluate_reschedule` | Implemented and tested |
| `save_calendar_changes` | Implemented with approval controls and tests |

### 4. Testing and Success Metrics

The project currently has **66 passing automated tests**, verified locally and in Google Colab.

LangGraph tests cover successful execution, missing-information interruption and resumption, temporary tool failures, step-budget limits, approval and rejection, and isolated conversation states.

The original proposal defined a target of **100% success across seven predefined scenarios**, with no constraint violations or unauthorized saves. This scenario-based metric remains the evaluation target; the passing test suite does not, by itself, establish that all seven original scenarios have been evaluated exactly as proposed.

### 5. Remaining Work and Risks

For Lessons 6–9, planned work includes systematic evaluation, considering retrieval where relevant, and improving deployment readiness. Multi-agent architecture is not currently planned because the approved design uses one agent.

Key remaining risks include the absence of an LLM-driven decision loop, incomplete verification of the original scenario-level evaluation plan, and the use of local JSON data and in-memory checkpointing rather than durable external integrations.

### 6. Team Contributions

**Heba Azaiza and Sirin Suleiman**

The project was developed as a team effort, with Heba Azaiza leading the technical implementation, integration, testing, and documentation. Sirin Suleiman participated as a team member and contributed to the project's development process.

Both students are responsible for understanding the system, its design decisions, and the submitted deliverables.
