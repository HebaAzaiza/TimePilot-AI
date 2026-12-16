# TimePilot AI — Milestone 2 Progress Report

**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Course:** AI Agents  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 16, 2026

### 1. Progress Against the Approved Proposal

TimePilot AI is a single-agent scheduling assistant designed to adjust students' weekly calendars while respecting fixed events, availability constraints, deadlines, and user approval.

Milestone 1 implemented four validated scheduling tools, session management, error handling, and plan-bound approval. Milestone 2 converted the workflow into a LangGraph `StateGraph` with typed state, conditional edges, step limits, `MemorySaver` checkpointing, `interrupt()` / `Command(resume)`, retries, and approval before saving.

The `model_decision` node implements **deterministic mock-model routing** based on tool results. Live LLM decision-making remains future work.

### 2. Milestone 1 Feedback and Changes

The approved proposal received **90/100**. Feedback requested precise scenario inputs and expected outputs, explicit protection against unauthorized changes to fixed events, and clearer decisions between direct scheduling, moving, and splitting tasks.

Fixed-event protection and related tests are implemented. Full evaluation of the original scenarios and richer scheduling-choice explanations remain incomplete.

### 3. Tool and Component Status

| Tool / component | Status |
|---|---|
| `read_week_calendar` | Implemented and tested |
| `check_availability` | Implemented and tested |
| `evaluate_reschedule` | Implemented and tested; deterministic |
| `save_calendar_changes` | Implemented and tested; approval-gated |
| `model_decision` | Implemented as a deterministic mock |
| Live LLM, external calendar, durable checkpoint storage | Not implemented; future work |

### 4. Verification and Success Metric

**78 automated tests passed** in Google Colab. The trace generator produced **41 entries**, demonstrating success, missing information with interrupt/resume, step-budget exhaustion, and transient tool failure with retry. Additional tests cover approval, rejection, and isolated `thread_id` sessions.

The original success target remains **100% success on seven predefined scenarios, with zero constraint violations or unauthorized saves**. Completion of the automated test suite does not establish full verification of those seven scenarios.

### 5. Next Steps and Risks (Lessons 6–9)

Planned work includes systematic scenario evaluation, improved scheduling-choice explanations, structured input validation, retrieval only where useful, and deployment planning. Multi-agent architecture is not currently justified.

Main risks are limited decision flexibility, lack of live LLM integration, incomplete original-scenario evaluation, and reliance on local JSON data and in-memory checkpoints.

### 6. Team Contributions

| Team member | Contribution |
|---|---|
| **Heba Azaiza** | Led implementation, LangGraph integration, testing, and documentation. |
| **Sirin Suleiman** | Final documentation and submission review, pending completion. |

Both students are responsible for understanding the submitted system and deliverables.
