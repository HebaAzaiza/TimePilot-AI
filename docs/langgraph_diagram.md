
# TimePilot AI — LangGraph Diagram

```mermaid
flowchart TD
    START([START]) --> B{Step budget available?}
    B -- No --> LIMIT[Step Limit Reached]
    B -- Yes --> LOAD[Load Calendar]

    LOAD --> C{Calendar loaded?}
    C -- No --> FINISH[Finish]
    C -- Yes --> INFO[Check Information]

    INFO --> D{Information complete?}
    D -- No --> INTERRUPT[Interrupt / Resume]
    INTERRUPT --> INFO
    D -- Yes --> E{Step budget available?}
    E -- No --> LIMIT
    E -- Yes --> CHECK[Check Availability]

    CHECK --> F{Availability result}
    F -- Retryable error --> G{Retry and budget available?}
    G -- Yes --> CHECK
    G -- No --> FINISH

    F -- Success --> H{Reschedule required?}
    H -- No --> FINISH
    H -- Yes --> I{Budget available?}
    I -- No --> LIMIT
    I -- Yes --> EVAL[Evaluate Reschedule]

    EVAL --> J{Approval flow and suggestion?}
    J -- No --> FINISH
    J -- Yes --> K{Budget available?}
    K -- No --> LIMIT
    K -- Yes --> APPROVAL[Request Approval / Interrupt]

    APPROVAL --> L{Approved?}
    L -- No --> FINISH
    L -- Yes --> M{Budget available?}
    M -- No --> LIMIT
    M -- Yes --> SAVE[Save Calendar Changes]

    SAVE --> FINISH
    LIMIT --> FINISH
    FINISH --> END([END])
```
