from collections.abc import Iterable

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.models import (
    CreateTaskRequest,
    SummaryResponse,
    TaskResponse,
    TaskStatus,
    UpdateTaskStatusRequest,
)
from backend.store import Task, TaskStore
from backend.summary import summarize_tasks
from backend.tasks import load_tasks


def create_app(initial_tasks: Iterable[Task] | None = None) -> FastAPI:
    app = FastAPI(title="Workflow Tracker")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST", "PATCH"],
    )
    store = TaskStore(load_tasks() if initial_tasks is None else initial_tasks)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/tasks", response_model=list[TaskResponse])
    def list_tasks(status: TaskStatus | None = None):
        return store.list_tasks(status)

    @app.post("/tasks", response_model=TaskResponse, status_code=201)
    def create_task(request: CreateTaskRequest):
        return store.create_task(request.title)

    @app.get("/tasks/{task_id}", response_model=TaskResponse)
    def get_task(task_id: int):
        task = store.get_task(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.patch("/tasks/{task_id}/status", response_model=TaskResponse)
    def update_task_status(task_id: int, request: UpdateTaskStatusRequest):
        task = store.update_status(task_id, request.status)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.get("/summary", response_model=SummaryResponse)
    def summary():
        return summarize_tasks(store.list_tasks())

    return app


app = create_app()
