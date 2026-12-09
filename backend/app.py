from collections.abc import Callable, Iterator
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.database import create_session_factory, database_engine
from backend.models import (
    CreateTaskRequest,
    SummaryResponse,
    TaskResponse,
    TaskStatus,
    UpdateTaskStatusRequest,
)
from backend.repository import TaskRepository
from backend.summary import summarize_tasks


def create_app(session_factory: Callable[[], Session] | None = None) -> FastAPI:
    app = FastAPI(title="Workflow Tracker")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST", "PATCH"],
    )
    factory_lock = Lock()

    def get_session() -> Iterator[Session]:
        nonlocal session_factory
        with factory_lock:
            if session_factory is None:
                engine = database_engine()
                if (engine.url.database or "").endswith("_test"):
                    engine.dispose()
                    raise RuntimeError("Inject a session factory to use a test database.")
                session_factory = create_session_factory(engine)
        with session_factory() as session:
            yield session

    def get_repository(session: Session = Depends(get_session)) -> TaskRepository:
        return TaskRepository(session)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/tasks", response_model=list[TaskResponse])
    def list_tasks(status: TaskStatus | None = None, session: Session = Depends(get_session)):
        return TaskRepository(session).list_tasks(status)

    @app.post("/tasks", response_model=TaskResponse, status_code=201)
    def create_task(request: CreateTaskRequest, session: Session = Depends(get_session)):
        task = TaskRepository(session).create_task(request.title)
        session.commit()
        return task

    @app.get("/tasks/{task_id}", response_model=TaskResponse)
    def get_task(task_id: int, repository: TaskRepository = Depends(get_repository)):
        task = repository.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.patch("/tasks/{task_id}/status", response_model=TaskResponse)
    def update_task_status(
        task_id: int, request: UpdateTaskStatusRequest, session: Session = Depends(get_session)
    ):
        task = TaskRepository(session).update_status(task_id, request.status)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        session.commit()
        return task

    @app.get("/summary", response_model=SummaryResponse)
    def summary(session: Session = Depends(get_session)):
        return summarize_tasks(TaskRepository(session).list_tasks())

    return app


app = create_app()
