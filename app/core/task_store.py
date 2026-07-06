"""In-memory store for background workflow tasks."""

import logging
import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

logger = logging.getLogger(__name__)


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowTask:
    task_id: str
    status: TaskStatus = TaskStatus.PENDING
    result: dict[str, Any] | None = None
    error: str | None = None


class TaskStore:
    """Simple in-memory task store for background workflows."""

    def __init__(self) -> None:
        self._tasks: dict[str, WorkflowTask] = {}

    def create_task(self) -> str:
        task_id = str(uuid.uuid4())
        self._tasks[task_id] = WorkflowTask(task_id=task_id)
        return task_id

    def get_task(self, task_id: str) -> WorkflowTask | None:
        return self._tasks.get(task_id)

    def update_task(
        self,
        task_id: str,
        status: TaskStatus | None = None,
        result: dict[str, Any] | None = None,
        error: str | None = None,
    ) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        if status is not None:
            task.status = status
        if result is not None:
            task.result = result
        if error is not None:
            task.error = error

    def delete_task(self, task_id: str) -> None:
        self._tasks.pop(task_id, None)


task_store = TaskStore()
