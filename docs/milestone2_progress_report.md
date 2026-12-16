# TimePilot AI — Milestone 2 Progress Report

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 16, 2026

### 1. Progress Against the Approved Proposal

TimePilot AI is a single-agent scheduling assistant that respects fixed events, availability constraints, deadlines, and user approval. Milestone 1 delivered four validated scheduling tools, session management, error handling, and plan-bound approval. Milestone 2 integrated these tools into a LangGraph `StateGraph` with typed state, conditional routing, step limits, retries, `MemorySaver` checkpointing, and human approval through `interrupt()` and `Command(resume)`. The `model_decision` node currently uses deterministic mock-model logic.

### 2. Milestone 1 Feedback and Improvements

Milestone 1 received **90/100**. Feedback requested clearer scenario inputs and expected outputs, protection of fixed events, and better explanations of direct scheduling, moving, and splitting decisions. Fixed-event protection and related tests have been implemented. Complete evaluation of the original scenarios and richer explanations remain pending.

### 3. Tool and Component Status

| Tool / Component | Status |
|---|---|
| `read_week_calendar` | Implemented and tested |
| `check_availability` | Implemented and tested |
| `evaluate_reschedule` | Implemented and tested |
| `save_calendar_changes` | Implemented and tested; approval required |
| `model_decision` | Deterministic mock-model routing |
| Live LLM / External calendar API | Future integration |
| Durable checkpoint storage | Future development; currently `MemorySaver` |

### 4. Verification and Updated Success Metric

**78 automated tests passed** in Google Colab. The generated log contains **41 trace entries**, covering successful execution, missing information with interrupt/resume, transient failure with retry, and step-budget exhaustion. Additional tests cover approval/rejection and isolation between two `thread_id` sessions.

The updated success target is **100% success across seven predefined scenarios, zero constraint violations, and zero unauthorized saves**. Full evaluation of the original seven scenarios remains pending.

### 5. Next Steps, Timeline, and Risks (Lessons 6–9)

| Planned work | Target |
|---|---|
| Evaluate all seven original scenarios and improve scheduling explanations | Lessons 6–7 |
| Strengthen structured input validation and evaluate retrieval where useful | Lessons 7–8 |
| Explore live LLM integration and deployment options | Lessons 8–9 |

**Risks:** Limited decision flexibility, incomplete scenario evaluation, local JSON storage, and in-memory checkpointing. Multi-agent architecture is not currently justified.

### 6. Team Contributions

| Team member | Contribution / Responsibility |
|---|---|
| Heba Azaiza | Agent implementation, LangGraph integration, automated testing, and technical documentation |
| Sirin Suleiman | Assigned responsibility for documentation review, deliverable verification, and submission preparation |

Both team members share responsibility for understanding the system and presenting the submitted work.
