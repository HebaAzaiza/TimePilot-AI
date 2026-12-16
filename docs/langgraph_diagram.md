# TimePilot AI — LangGraph Diagram

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team members:** Heba Azaiza and Sirin Suleiman  
**Milestone:** 2

---

This diagram represents the current LangGraph workflow, including scheduling tool calls, conditional routing, interrupts, approval handling, and step-budget control.

The `model_decision` node supports deterministic mock routing by default and optional live Gemini routing. Both modes use the same graph structure, and model decisions are restricted to permitted actions.

```mermaid
flowchart TD
    START([START]) --> B{Step budget available?}

    B -- No --> LIMIT[step_limit_reached]
    B -- Yes --> LOAD[load_calendar]

    LOAD -- Error --> FINISH[finish]
    LOAD -- Success --> INFO[check_information]

    INFO -- Missing information --> INTERRUPT([interrupt / resume])
    INTERRUPT --> INFO

    INFO -- Ready, budget available --> CHECK[check_availability]
    INFO -- Budget exhausted --> LIMIT
    INFO -- Invalid resume --> FINISH

    CHECK --> MODEL[model_decision]

    MODEL -- Retryable error, attempts remaining --> CHECK
    MODEL -- Conflict and reschedule requested --> EVAL[evaluate_reschedule]
    MODEL -- Available / no further action --> FINISH
    MODEL -- Non-retryable error / retries exhausted --> FINISH
    MODEL -- Step budget exhausted --> LIMIT

    EVAL -- No approval flow / no suggestion --> FINISH
    EVAL -- Approval required, budget available --> APPROVAL[request_approval]
    EVAL -- Approval required, budget exhausted --> LIMIT

    APPROVAL -- Rejected / invalid approval --> FINISH
    APPROVAL -- Approved, budget available --> SAVE[save_calendar_changes]
    APPROVAL -- Approved, budget exhausted --> LIMIT

    SAVE --> FINISH
    LIMIT --> FINISH
    FINISH --> END([END])
```

## Notes

- `model_decision` supports deterministic mock routing by default and optional live Gemini routing.
- Gemini selects only from permitted next actions; it cannot directly invoke arbitrary tools or bypass approval requirements.
- Failed or invalid Gemini decisions fall back to deterministic routing.
- `check_availability` passes its result to `model_decision`.
- Depending on the tool result and remaining execution budget, the workflow may retry an availability check, evaluate rescheduling options, finish, or stop at the step limit.
- Missing scheduling information triggers an interrupt inside `check_information`.
- `request_approval` also uses interrupt/resume.
- Calendar changes are saved only after explicit user approval.
- `MemorySaver` supports in-memory checkpointing with isolated `thread_id` conversations.
- Step-budget checks prevent additional tool calls when the configured budget is exhausted.
- The diagram illustrates the logical workflow; the exact execution path depends on the scheduling request, tool results, and permitted routing decisions.
