"""Core scheduling logic."""

from collections import deque
from typing import Any

from app.errors import DependencyCycleError, InvalidInputError
from app.models import AgentTask, ExecutionPlan


def parse_tasks(payload: dict[str, Any]) -> list[AgentTask]:
    raw_tasks = payload.get("tasks")
    if not isinstance(raw_tasks, list):
        raise InvalidInputError("payload must include a 'tasks' list")

    tasks: list[AgentTask] = []
    seen_ids: set[str] = set()

    for index, raw_task in enumerate(raw_tasks):
        if not isinstance(raw_task, dict):
            raise InvalidInputError(f"task at index {index} must be an object")

        task_id = _require_non_empty_string(raw_task, "id", index)
        if task_id in seen_ids:
            raise InvalidInputError(f"duplicate task id: {task_id}")
        seen_ids.add(task_id)

        task_type = _require_non_empty_string(raw_task, "type", index)
        estimated_seconds = _require_positive_int(raw_task, "estimated_seconds", index)
        dependencies = _parse_dependencies(raw_task, task_id, index)

        tasks.append(
            AgentTask(
                id=task_id,
                type=task_type,
                estimated_seconds=estimated_seconds,
                dependencies=dependencies,
            )
        )

    task_ids = {task.id for task in tasks}
    for task in tasks:
        for dependency in task.dependencies:
            if dependency not in task_ids:
                raise InvalidInputError(
                    f"unknown dependency: task {task.id} depends on {dependency}"
                )

    return tasks


def build_execution_plan(tasks: list[AgentTask]) -> ExecutionPlan:
    tasks_by_id = {task.id: task for task in tasks}
    children, in_degree = _build_graph(tasks)
    execution_batches, topological_order = _build_execution_batches(tasks, children, in_degree)
    critical_path_seconds = _calculate_critical_path_seconds(tasks_by_id, topological_order)
    task_statuses = {task.id: "completed" for task in tasks}

    return ExecutionPlan(
        execution_batches=execution_batches,
        critical_path_seconds=critical_path_seconds,
        task_statuses=task_statuses,
    )


def solve(payload: dict[str, Any]) -> dict[str, object]:
    tasks = parse_tasks(payload)
    return build_execution_plan(tasks).to_dict()


def _require_non_empty_string(raw_task: dict[str, Any], field: str, index: int) -> str:
    value = raw_task.get(field)
    if not isinstance(value, str) or not value.strip():
        raise InvalidInputError(f"task at index {index} must include a non-empty '{field}'")
    return value


def _require_positive_int(raw_task: dict[str, Any], field: str, index: int) -> int:
    value = raw_task.get(field)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise InvalidInputError(f"task at index {index} must include a positive integer '{field}'")
    return value


def _parse_dependencies(raw_task: dict[str, Any], task_id: str, index: int) -> tuple[str, ...]:
    raw_dependencies = raw_task.get("dependencies")
    if not isinstance(raw_dependencies, list):
        raise InvalidInputError(f"task at index {index} must include a 'dependencies' list")

    dependencies: list[str] = []
    seen_dependencies: set[str] = set()
    for dependency_index, dependency in enumerate(raw_dependencies):
        if not isinstance(dependency, str) or not dependency.strip():
            raise InvalidInputError(
                f"dependency at index {dependency_index} for task {task_id} must be a non-empty string"
            )
        if dependency in seen_dependencies:
            raise InvalidInputError(f"duplicate dependency: task {task_id} depends on {dependency}")
        seen_dependencies.add(dependency)
        dependencies.append(dependency)

    return tuple(dependencies)


def _build_graph(tasks: list[AgentTask]) -> tuple[dict[str, list[str]], dict[str, int]]:
    children = {task.id: [] for task in tasks}
    in_degree = {task.id: 0 for task in tasks}

    for task in tasks:
        for dependency in task.dependencies:
            children[dependency].append(task.id)
            in_degree[task.id] += 1

    return children, in_degree


def _build_execution_batches(
    tasks: list[AgentTask],
    children: dict[str, list[str]],
    in_degree: dict[str, int],
) -> tuple[list[list[str]], list[str]]:
    task_order = [task.id for task in tasks]
    ready = deque(task_id for task_id in task_order if in_degree[task_id] == 0)
    execution_batches: list[list[str]] = []
    topological_order: list[str] = []

    while ready:
        current_batch = list(ready)
        ready.clear()
        execution_batches.append(current_batch)

        next_ready: list[str] = []
        for task_id in current_batch:
            topological_order.append(task_id)
            for child in children[task_id]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    next_ready.append(child)

        ready.extend(next_ready)

    if len(topological_order) != len(tasks):
        raise DependencyCycleError("dependency cycle detected")

    return execution_batches, topological_order


def _calculate_critical_path_seconds(
    tasks_by_id: dict[str, AgentTask],
    topological_order: list[str],
) -> int:
    earliest_finish: dict[str, int] = {}

    for task_id in topological_order:
        task = tasks_by_id[task_id]
        earliest_start = 0
        if task.dependencies:
            earliest_start = max(earliest_finish[dependency] for dependency in task.dependencies)
        earliest_finish[task_id] = earliest_start + task.estimated_seconds

    return max(earliest_finish.values(), default=0)
