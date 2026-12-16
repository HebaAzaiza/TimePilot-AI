"""Generate LangGraph execution traces for Milestone 2."""

import json
from pathlib import Path
from unittest.mock import patch

from langgraph.types import Command
from src import langgraph_agent
from src.langgraph_agent import build_graph

ROOT = Path(__file__).resolve().parent
CALENDAR_PATH = str(ROOT / "data" / "sample_calendar.json")
OUTPUT = ROOT / "docs" / "langgraph_traces.txt"
PATHS_DIR = ROOT / "docs" / "langgraph_paths"


def record_stream(graph, inputs, config, title):
    lines = [f"\n=== {title} ==="]
    for event in graph.stream(inputs, config=config, stream_mode="updates"):
        lines.append(json.dumps(event, indent=2, default=str))
    return lines


def main():
    traces = {}

    # Path 1: Successful availability check
    graph = build_graph()
    config = {"configurable": {"thread_id": "trace-success"}}
    traces["path1_success.txt"] = record_stream(
        graph,
        {
            "calendar_path": CALENDAR_PATH,
            "action": "check",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 10,
        },
        config,
        "PATH 1: SUCCESS",
    )

    # Path 2: Missing information and resume (same graph and thread)
    graph = build_graph()
    config = {"configurable": {"thread_id": "trace-interrupt"}}
    path2 = record_stream(
        graph,
        {
            "calendar_path": CALENDAR_PATH,
            "action": "check",
            "day": "Monday",
            "steps": 0,
            "max_steps": 10,
        },
        config,
        "PATH 2A: INTERRUPT",
    )
    path2 += record_stream(
        graph,
        Command(resume={"start": "12:00", "end": "13:00"}),
        config,
        "PATH 2B: RESUME",
    )
    traces["path2_interrupt_resume.txt"] = path2

    # Path 3: Step budget reached
    graph = build_graph()
    config = {"configurable": {"thread_id": "trace-step-limit"}}
    traces["path3_step_limit.txt"] = record_stream(
        graph,
        {
            "calendar_path": CALENDAR_PATH,
            "action": "check",
            "day": "Monday",
            "start": "12:00",
            "end": "13:00",
            "steps": 0,
            "max_steps": 2,
        },
        config,
        "PATH 3: STEP LIMIT",
    )

    # Path 4: Temporary failure followed by retry
    graph = build_graph()
    config = {"configurable": {"thread_id": "trace-retry"}}
    original_invoke = langgraph_agent.invoke_tool
    attempts = {"count": 0}

    def temporary_failure(name, **kwargs):
        if name == "check_availability":
            attempts["count"] += 1
            if attempts["count"] == 1:
                return {
                    "status": "error",
                    "error_type": "TEMPORARY_FAILURE",
                    "message": "Simulated temporary tool failure.",
                    "retryable": True,
                }
        return original_invoke(name, **kwargs)

    with patch.object(langgraph_agent, "invoke_tool", side_effect=temporary_failure):
        traces["path4_retry.txt"] = record_stream(
            graph,
            {
                "calendar_path": CALENDAR_PATH,
                "action": "check",
                "day": "Monday",
                "start": "12:00",
                "end": "13:00",
                "steps": 0,
                "max_steps": 10,
            },
            config,
            "PATH 4: TEMPORARY FAILURE AND RETRY",
        )

    # Path 5: Two isolated conversations
    graph = build_graph()
    isolated_lines = []
    for thread_id, day in [
        ("isolated-thread-A", "Monday"),
        ("isolated-thread-B", "Tuesday"),
    ]:
        config = {"configurable": {"thread_id": thread_id}}
        isolated_lines += record_stream(
            graph,
            {
                "calendar_path": CALENDAR_PATH,
                "action": "check",
                "day": day,
                "start": "12:00",
                "end": "13:00",
                "steps": 0,
                "max_steps": 10,
            },
            config,
            f"ISOLATED THREAD: {thread_id}",
        )
        snapshot = graph.get_state(config)
        isolated_lines.append(
            json.dumps(
                {
                    "thread_id": thread_id,
                    "saved_day": snapshot.values.get("day"),
                    "status": snapshot.values.get("status"),
                },
                indent=2,
            )
        )
    traces["path5_isolated_threads.txt"] = isolated_lines

    # Preserve the original combined trace, and also save per-path traces.
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    PATHS_DIR.mkdir(parents=True, exist_ok=True)
    all_lines = []
    for filename, path_lines in traces.items():
        (PATHS_DIR / filename).write_text("\n".join(path_lines), encoding="utf-8")
        all_lines.extend(path_lines)

    OUTPUT.write_text("\n".join(all_lines), encoding="utf-8")
    print(f"Traces saved to: {OUTPUT}")
    print(f"Individual traces saved to: {PATHS_DIR}")
    print(f"Recorded {len(all_lines)} trace entries across {len(traces)} path files.")


if __name__ == "__main__":
    main()
