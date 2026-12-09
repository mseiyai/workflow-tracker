from typing import Literal

from fastapi import FastAPI, HTTPException

from backend.summary import summarize_tasks
from backend.tasks import filter_tasks, load_tasks


app = FastAPI(title="Workflow Tracker")
TaskStatus = Literal["pending", "in_progress", "done"]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/tasks")
def list_tasks(status: TaskStatus | None = None):
    return filter_tasks(load_tasks(), status)


@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    for task in load_tasks():
        if task["id"] == task_id:
            return task
    raise HTTPException(status_code=404, detail="Task not found")


@app.get("/summary")
def summary():
    return summarize_tasks(load_tasks())
