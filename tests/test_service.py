import pytest

from app.errors import DependencyCycleError, InvalidInputError
from app.service import solve


def test_solve_returns_batches_and_critical_path_for_sample_graph() -> None:
    result = solve(
        {
            "tasks": [
                {
                    "id": "fetch_user_context",
                    "type": "data_fetch",
                    "estimated_seconds": 2,
                    "dependencies": [],
                },
                {
                    "id": "generate_answer",
                    "type": "llm_call",
                    "estimated_seconds": 8,
                    "dependencies": ["fetch_user_context"],
                },
                {
                    "id": "check_safety",
                    "type": "tool_call",
                    "estimated_seconds": 3,
                    "dependencies": ["generate_answer"],
                },
                {
                    "id": "summarize_trace",
                    "type": "summarize",
                    "estimated_seconds": 4,
                    "dependencies": ["generate_answer"],
                },
            ]
        }
    )

    assert result["execution_batches"] == [
        ["fetch_user_context"],
        ["generate_answer"],
        ["check_safety", "summarize_trace"],
    ]
    assert result["critical_path_seconds"] == 14
    assert result["task_statuses"] == {
        "fetch_user_context": "completed",
        "generate_answer": "completed",
        "check_safety": "completed",
        "summarize_trace": "completed",
    }


def test_solve_returns_parallel_first_batch() -> None:
    result = solve(
        {
            "tasks": [
                {
                    "id": "fetch_profile",
                    "type": "data_fetch",
                    "estimated_seconds": 2,
                    "dependencies": [],
                },
                {
                    "id": "fetch_history",
                    "type": "data_fetch",
                    "estimated_seconds": 5,
                    "dependencies": [],
                },
                {
                    "id": "generate_plan",
                    "type": "llm_call",
                    "estimated_seconds": 7,
                    "dependencies": ["fetch_profile", "fetch_history"],
                },
            ]
        }
    )

    assert result["execution_batches"] == [["fetch_profile", "fetch_history"], ["generate_plan"]]
    assert result["critical_path_seconds"] == 12


def test_solve_allows_empty_task_list() -> None:
    result = solve({"tasks": []})

    assert result == {
        "execution_batches": [],
        "critical_path_seconds": 0,
        "task_statuses": {},
    }


def test_solve_rejects_duplicate_task_id() -> None:
    with pytest.raises(InvalidInputError, match="duplicate task id"):
        solve(
            {
                "tasks": [
                    {"id": "a", "type": "llm_call", "estimated_seconds": 1, "dependencies": []},
                    {"id": "a", "type": "tool_call", "estimated_seconds": 1, "dependencies": []},
                ]
            }
        )


def test_solve_rejects_unknown_dependency() -> None:
    with pytest.raises(InvalidInputError, match="unknown dependency"):
        solve(
            {
                "tasks": [
                    {
                        "id": "generate_plan",
                        "type": "llm_call",
                        "estimated_seconds": 7,
                        "dependencies": ["fetch_history"],
                    }
                ]
            }
        )


def test_solve_rejects_dependency_cycle() -> None:
    with pytest.raises(DependencyCycleError, match="dependency cycle detected"):
        solve(
            {
                "tasks": [
                    {"id": "a", "type": "llm_call", "estimated_seconds": 2, "dependencies": ["c"]},
                    {"id": "b", "type": "tool_call", "estimated_seconds": 3, "dependencies": ["a"]},
                    {"id": "c", "type": "summarize", "estimated_seconds": 1, "dependencies": ["b"]},
                ]
            }
        )


@pytest.mark.parametrize("value", [0, -1, "2", True])
def test_solve_rejects_invalid_estimated_seconds(value: object) -> None:
    with pytest.raises(InvalidInputError, match="positive integer"):
        solve(
            {
                "tasks": [
                    {
                        "id": "a",
                        "type": "llm_call",
                        "estimated_seconds": value,
                        "dependencies": [],
                    }
                ]
            }
        )


def test_solve_rejects_invalid_dependencies_type() -> None:
    with pytest.raises(InvalidInputError, match="dependencies"):
        solve(
            {
                "tasks": [
                    {
                        "id": "a",
                        "type": "llm_call",
                        "estimated_seconds": 1,
                        "dependencies": "b",
                    }
                ]
            }
        )


def test_solve_rejects_duplicate_dependency() -> None:
    with pytest.raises(InvalidInputError, match="duplicate dependency"):
        solve(
            {
                "tasks": [
                    {"id": "a", "type": "data_fetch", "estimated_seconds": 1, "dependencies": []},
                    {
                        "id": "b",
                        "type": "llm_call",
                        "estimated_seconds": 2,
                        "dependencies": ["a", "a"],
                    },
                ]
            }
        )
