"""Data models used by the scheduler."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentTask:
    id: str
    type: str
    estimated_seconds: int
    dependencies: tuple[str, ...]


@dataclass(frozen=True)
class ExecutionPlan:
    execution_batches: list[list[str]]
    critical_path_seconds: int
    task_statuses: dict[str, str]

    def to_dict(self) -> dict[str, object]:
        return {
            "execution_batches": self.execution_batches,
            "critical_path_seconds": self.critical_path_seconds,
            "task_statuses": self.task_statuses,
        }
