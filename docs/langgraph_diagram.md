
# TimePilot AI — LangGraph Diagram

**Course:** AI Agents  
**Project:** TimePilot AI – Adaptive Weekly Rescheduling Agent  
**Team members:** Heba Azaiza and Sirin Suleiman  
**Milestone:** 2

---

This diagram represents the current LangGraph workflow, including the deterministic mock model, tool calls, conditional routing, interrupts, and step-budget control.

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

- `model_decision` is a deterministic mock model.
- `check_availability` returns its result to `model_decision`.
- The model can retry availability checks, evaluate a
  scheduling conflict, finish, or stop at the step limit.
- Missing scheduling information triggers an interrupt
  inside `check_information`.
- `request_approval` also uses interrupt/resume.
- Calendar changes are saved only after explicit approval.
- `MemorySaver` supports checkpointing with `thread_id`.
- Step-budget checks prevent additional tool calls
  when the configured budget is exhausted.
