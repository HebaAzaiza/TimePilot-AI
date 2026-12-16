# TimePilot AI — Milestone 2 Progress Report

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 16, 2026

### 1. Progress Against the Approved Proposal

TimePilot AI is a single-agent scheduling assistant that considers fixed events, availability, deadlines, and user approval. Milestone 1 delivered four validated scheduling tools, session management, error handling, and plan-bound approval.

Milestone 2 integrated these tools into a LangGraph `StateGraph` with typed state, conditional routing, bounded retries, step limits, `MemorySaver` checkpointing, and human interaction using `interrupt()` and `Command(resume=...)`. A `model_decision` node provides deterministic mock routing by default and optional bounded Gemini routing. Safety-critical constraints are enforced by application logic, with deterministic fallback for invalid or failed model decisions.

### 2. Milestone 1 Feedback

Milestone 1 received **90/100**. Feedback requested clearer scenario inputs and expected outputs, stronger protection of fixed events, and better explanations of scheduling, moving, and splitting decisions. Fixed-event protection and related tests have been implemented. Full evaluation of the original scenarios and richer explanations remain future work.

### 3. Tool and Component Status

| Tool / Component | Status |
|---|---|
| `read_week_calendar` | Implemented and tested |
| `check_availability` | Implemented and tested |
| `evaluate_reschedule` | Implemented and tested |
| `save_calendar_changes` | Implemented and tested; approval required |
| `model_decision` | Mock default; optional bounded Gemini mode, with simulated routing tests and a live two-option demonstration |
| External calendar API | Not implemented; local JSON used |
| Durable checkpoints | Not implemented; `MemorySaver` used |

### 4. Verification and Success Metrics

**82 automated tests passed** in Google Colab (`82 passed in 3.43s`). The suite includes four additional tests for the optional Gemini routing mode using a simulated model response, covering permitted action choices, deterministic fallback after a model error, and step-limit enforcement.

The project generated **41 trace entries** across five path files and a combined log, covering:

1. Successful execution.
2. Missing information → `interrupt()` → `Command(resume=...)`.
3. Step-budget exhaustion and controlled stopping.
4. Transient tool failure followed by retry.
5. Isolation of two checkpointed `thread_id` conversations.

Additional tests cover approval and rejection before calendar changes. Evidence is available in `docs/langgraph_paths/`, `docs/langgraph_traces.txt`, and `docs/langgraph_diagram.md`.

Optional live Gemini demonstrations were verified separately from the automated test suite. In the newer demonstration, Gemini received two permitted actions—`evaluate_reschedule` and `finish`—and selected `evaluate_reschedule` in response to a simulated calendar conflict. The LangGraph workflow then executed the rescheduling-evaluation tool and stopped when no alternative was available.

These live demonstrations are **not included in the 82 automated tests**. The automated Gemini-mode tests use simulated model responses rather than live API calls.

**Updated success target:** 100% success across seven predefined scenarios, zero constraint violations, and zero unauthorized saves. Full evaluation of the seven original scenarios remains pending.

### 5. Next Steps and Risks (Lessons 6–9)

| Planned work | Target |
|---|---|
| Evaluate seven scenarios and improve explanations | Lessons 6–7 |
| Strengthen input validation and assess retrieval needs | Lessons 7–8 |
| Evaluate Gemini routing more systematically and explore deployment | Lessons 8–9 |

**Risks:** Limited routing flexibility, incomplete original-scenario evaluation, external-model dependency in optional mode, local JSON storage, and in-memory checkpoints. A multi-agent architecture is not currently justified.

### 6. Team Contributions

| Member | Contribution / Area of Responsibility |
|---|---|
| Heba Azaiza | Agent implementation, LangGraph integration, automated testing, and technical documentation |
| Sirin Suleiman | Documentation review, deliverable verification, and submission preparation |

Both team members collaborated on the project and share responsibility for understanding, reviewing, and presenting the submitted system.
