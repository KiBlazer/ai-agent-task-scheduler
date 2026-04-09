"""Domain-specific exceptions for the scheduler."""


class SchedulerError(Exception):
    """Base exception for expected scheduler errors."""


class InvalidInputError(SchedulerError):
    """Raised when the input payload is invalid."""


class DependencyCycleError(SchedulerError):
    """Raised when the task dependency graph contains a cycle."""
