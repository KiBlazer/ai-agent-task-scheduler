# AI Agent Task Scheduler

This project solves a coding assignment for scheduling AI Agent tasks with dependencies. It validates a JSON task graph, detects dependency cycles, groups tasks into parallel execution batches, calculates the critical path duration, and returns simulated task statuses.

## Problem Understanding

Each task has an `id`, `type`, `estimated_seconds`, and `dependencies`. A task can only run after all its dependencies finish. Tasks in the same batch can run in parallel.

The output includes:

- `execution_batches`: valid parallel execution layers
- `critical_path_seconds`: longest dependency path duration
- `task_statuses`: simulated final status for each task

## How to Run

Conda quick start:

```bash
conda env create -f environment.yml
conda activate ai-agent-task-scheduler
python -m app.main --input examples/sample_input.json
pytest
```

Quick smoke test without installing the package:

```bash
PYTHONPATH=src python -m app.main --input examples/sample_input.json
```

Cycle detection example:

```bash
PYTHONPATH=src python -m app.main --input examples/cycle_input.json
```

## Example

Input:

```json
{
  "tasks": [
    {
      "id": "fetch_user_context",
      "type": "data_fetch",
      "estimated_seconds": 2,
      "dependencies": []
    },
    {
      "id": "generate_answer",
      "type": "llm_call",
      "estimated_seconds": 8,
      "dependencies": ["fetch_user_context"]
    },
    {
      "id": "check_safety",
      "type": "tool_call",
      "estimated_seconds": 3,
      "dependencies": ["generate_answer"]
    },
    {
      "id": "summarize_trace",
      "type": "summarize",
      "estimated_seconds": 4,
      "dependencies": ["generate_answer"]
    }
  ]
}
```

Output:

```json
{
  "execution_batches": [
    ["fetch_user_context"],
    ["generate_answer"],
    ["check_safety", "summarize_trace"]
  ],
  "critical_path_seconds": 14,
  "task_statuses": {
    "fetch_user_context": "completed",
    "generate_answer": "completed",
    "check_safety": "completed",
    "summarize_trace": "completed"
  }
}
```

## Algorithm

The scheduler builds a directed graph where each edge points from dependency to dependent task. It uses Kahn's algorithm to generate parallel execution batches and detect cycles. It then calculates the critical path with dynamic programming over the topological order:

```text
earliest_finish[task] = max(earliest_finish[dependency]) + estimated_seconds[task]
```

For tasks without dependencies, `earliest_finish` is their own `estimated_seconds`.

## Complexity

Let `N` be the number of tasks and `E` be the number of dependency edges.

- Time complexity: `O(N + E)`
- Space complexity: `O(N + E)`

## Project Structure

```text
.
├── README.md
├── environment.yml
├── pyproject.toml
├── examples/
│   ├── cycle_input.json
│   ├── parallel_input.json
│   ├── sample_input.json
│   └── sample_output.json
├── src/
│   └── app/
│       ├── __init__.py
│       ├── errors.py
│       ├── main.py
│       ├── models.py
│       ├── service.py
│       └── utils.py
└── tests/
    ├── __init__.py
    ├── test_main.py
    └── test_service.py
```

## Design Decisions

- The implementation uses only the Python standard library and `pytest`.
- Task `type` is validated as a non-empty string, but not restricted to a fixed enum so future task types can be added.
- Same-level task order follows the input order to make output deterministic.
- All tasks in a valid DAG are marked as `completed` because this assignment simulates execution instead of running real workers.
- CLI errors are written to stderr with exit code `1`, which makes failures easy to test and automate.

## Trade-offs

- FastAPI is not included in the base solution because the assignment only requires a CLI, and the core graph logic is the main evaluation target.
- The service does not execute tasks asynchronously or persist state. A production system would need a queue, workers, retries, timeouts, and durable storage.
- Duplicate dependencies inside one task are rejected instead of silently deduplicated to surface input quality issues early.

## Future Improvements

- Add `POST /schedule` with FastAPI.
- Return per-task earliest start and finish times.
- Add retry and failure simulation.
- Persist task runs in a database.
- Deploy the scheduler as an AWS Lambda or containerized ECS service.
