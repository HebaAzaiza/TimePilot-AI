# TimePilot AI — Milestone 2 Progress Report

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 16, 2026

### 1. Progress Against the Approved Proposal

TimePilot AI is a single-agent scheduling assistant that respects fixed events, availability constraints, deadlines, and user approval. Milestone 1 delivered four validated scheduling tools, session management, error handling, and plan-bound approval.

Milestone 2 integrated these tools into a LangGraph `StateGraph` with typed state, conditional routing, step limits, retries, `MemorySaver` checkpointing, and human approval through `interrupt()` and `Command(resume=...)`. The `model_decision` node supports deterministic mock routing by default and optional live Gemini routing among restricted next actions. Safety-critical constraints remain enforced by application logic, and invalid or failed model decisions fall back to deterministic routing. This is bounded model-assisted routing rather than unrestricted autonomous planning.

### 2. Milestone 1 Feedback and Improvements

Milestone 1 received **90/100**. Feedback requested clearer scenario inputs and expected outputs, protection of fixed events, and better explanations of direct scheduling, moving, and splitting decisions. Fixed-event protection and related tests have been implemented. Complete evaluation of the original scenarios and richer explanations remain pending.

### 3. Tool and Component Status

| Tool / Component | Status |
|---|---|
| `read_week_calendar` | Implemented and tested |
| `check_availability` | Implemented and tested |
| `evaluate_reschedule` | Implemented and tested |
| `save_calendar_changes` | Implemented and tested; approval required |
| `model_decision` | Deterministic mock routing (default); optional bounded Gemini routing implemented |
| Live Gemini demonstration | Reported as verified separately; not part of the 78 automated mock-mode tests |
| External calendar API | Future integration; current demonstration uses local JSON |
| Durable checkpoint storage | Future development; currently `MemorySaver` |

### 4. Verification and Updated Success Metric

**78 automated tests passed** in the deterministic mock configuration in Google Colab. The latest verified Google Colab run reported 78 passed in 2.14s. The trace generator produced **41 trace entries** across five individual path files, as well as a combined log:

1. Successful execution.
2. Missing information with `interrupt()` and `Command(resume=...)`.
3. Step-budget exhaustion with controlled stopping.
4. Transient failure followed by retry.
5. Isolation between two `thread_id` conversations.

Additional tests cover approval and rejection before saving calendar changes. The individual traces are available in `docs/langgraph_paths/`, and the combined trace is in `docs/langgraph_traces.txt`.

The updated success target is **100% success across seven predefined scenarios, zero constraint violations, and zero unauthorized saves**. Full evaluation of the original seven scenarios remains pending. The mock-mode test results do not establish comprehensive reliability of the optional live Gemini mode.

### 5. Next Steps, Timeline, and Risks (Lessons 6–9)

| Planned work | Target |
|---|---|
| Evaluate all seven original scenarios and improve scheduling explanations | Lessons 6–7 |
| Strengthen structured input validation and evaluate retrieval where useful | Lessons 7–8 |
| Evaluate the existing optional Gemini mode more systematically and explore deployment options | Lessons 8–9 |

**Risks:** Limited decision flexibility, incomplete original-scenario evaluation, dependency on an external model service in optional live mode, local JSON storage, and in-memory checkpointing. Multi-agent architecture is not currently justified.

### 6. Team Contributions

| Team member | Contribution / Responsibility |
|---|---|
| Heba Azaiza | Agent implementation, LangGraph integration, automated testing, and technical documentation |
| Sirin Suleiman | Assigned responsibility for documentation review, deliverable verification, and submission preparation |

Both team members share responsibility for understanding the system and presenting the submitted work.
