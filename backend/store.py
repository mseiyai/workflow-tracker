from collections.abc import Iterable
from threading import Lock
from typing import TypedDict

from backend.tasks import filter_tasks


class Task(TypedDict):
    id: int
    title: str
    status: str


class TaskStore:
    def __init__(self, tasks: Iterable[Task]):
        self._tasks = {task["id"]: task.copy() for task in tasks}
        self._next_id = max(self._tasks, default=0) + 1
        self._lock = Lock()

    def list_tasks(self, status: str | None = None) -> list[Task]:
        with self._lock:
            return [task.copy() for task in filter_tasks(self._tasks.values(), status)]

    def get_task(self, task_id: int) -> Task | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return task.copy() if task is not None else None

    def create_task(self, title: str) -> Task:
        with self._lock:
            task = Task(id=self._next_id, title=title, status="pending")
            self._tasks[self._next_id] = task
            self._next_id += 1
            return task.copy()

    def update_status(self, task_id: int, status: str) -> Task | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            task["status"] = status
            return task.copy()
