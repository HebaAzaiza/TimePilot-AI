# TimePilot AI — Milestone 2 Progress Report

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team:** Heba Azaiza and Sirin Suleiman  
**Date:** December 16, 2026

### 1. Progress Against the Approved Proposal

TimePilot AI is a single-agent assistant that reschedules students' weekly activities while respecting fixed events, availability constraints, deadlines, and user approval. Milestone 1 delivered four validated scheduling tools, session management, error handling, and plan-bound approval. Milestone 2 integrated these tools into a LangGraph `StateGraph` with typed state, conditional routing, step limits, retries, `MemorySaver` checkpointing, and human approval through `interrupt()` and `Command(resume)`. The `model_decision` node uses deterministic mock-model logic; live LLM integration remains future work.

### 2. Milestone 1 Feedback and Improvements

Milestone 1 received **90/100**. Feedback requested clearer scenario inputs and expected outputs, protection against unauthorized changes to fixed events, and better explanations of direct scheduling, moving, and splitting decisions. Fixed-event protection and related tests have been implemented. Complete evaluation of the original scenarios and richer scheduling explanations remain pending.

### 3. Tool and Component Status

- **Implemented and tested:** `read_week_calendar`, `check_availability`, `evaluate_reschedule`, and `save_calendar_changes` (approval-gated).
- **Mock-model component:** `model_decision`, providing deterministic routing based on tool results.
- **Not yet implemented:** Live LLM integration, external calendar integration, and durable checkpoint storage.

### 4. Verification and Updated Success Metric

**78 automated tests passed** in a clean Google Colab environment. The generated trace log contains **41 entries** demonstrating four execution paths: successful completion, missing information with interrupt/resume, step-budget exhaustion, and transient tool failure with retry. Additional tests cover approval/rejection and isolation between two `thread_id` sessions.

The success target remains **100% success across seven predefined scenarios, with zero constraint violations and zero unauthorized saves**. The current test results do not yet establish complete evaluation of all seven original scenarios.

### 5. Next Steps and Risks (Lessons 6–9)

Planned work includes systematic evaluation of the seven scenarios, improved scheduling-choice explanations, stronger structured input validation, selective retrieval where useful, and deployment planning. A multi-agent architecture is not currently justified.

Key risks include limited decision flexibility, lack of live LLM integration, incomplete scenario evaluation, and reliance on local JSON data and in-memory checkpoints.

### 6. Team Contributions

- **Heba Azaiza:** Led agent implementation, LangGraph integration, automated testing, and technical documentation.
- **Sirin Suleiman:** Assigned responsibility for documentation review, deliverable verification, and final submission preparation.

Both team members share responsibility for project planning, understanding the system, and presenting the submitted work.
