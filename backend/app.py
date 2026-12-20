import os
from collections.abc import Callable, Iterator
from pathlib import Path
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from backend.auth import (
    DUMMY_PASSWORD_HASH,
    InvalidAccessTokenError,
    create_access_token,
    decode_access_token,
    verify_password,
)
from backend.database import create_session_factory, database_engine
from backend.db_models import UserRecord
from backend.models import (
    CreateTaskRequest,
    SummaryResponse,
    TaskResponse,
    TaskStatus,
    TokenResponse,
    UpdateTaskStatusRequest,
    UserResponse,
    VersionResponse,
)
from backend.repository import TaskRepository, UserRepository
from backend.summary import summarize_tasks


FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend_dist"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)


def authentication_error(detail: str = "Invalid authentication credentials") -> HTTPException:
    return HTTPException(
        status_code=401,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def create_app(session_factory: Callable[[], Session] | None = None) -> FastAPI:
    app = FastAPI(title="Workflow Tracker")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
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

    def get_current_user(
        token: str | None = Depends(oauth2_scheme),
        session: Session = Depends(get_session),
    ) -> UserRecord:
        if token is None:
            raise authentication_error()
        try:
            user_id = decode_access_token(token)
        except InvalidAccessTokenError:
            raise authentication_error() from None
        user = UserRepository(session).get_by_id(user_id)
        if user is None or not user.is_active:
            raise authentication_error()
        return user

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/version", response_model=VersionResponse)
    def version():
        commit = os.environ.get("RENDER_GIT_COMMIT") or "local"
        return {"version": commit[:12]}

    @app.post("/auth/token", response_model=TokenResponse)
    def login(
        form: OAuth2PasswordRequestForm = Depends(),
        session: Session = Depends(get_session),
    ):
        user = UserRepository(session).get_by_username(form.username)
        encoded_password = user.password_hash if user is not None else DUMMY_PASSWORD_HASH
        password_is_valid = verify_password(form.password, encoded_password)
        if user is None or not password_is_valid or not user.is_active:
            raise authentication_error("Invalid username or password")
        return {"access_token": create_access_token(user.id), "token_type": "bearer"}

    @app.get("/auth/me", response_model=UserResponse)
    def current_user(user: UserRecord = Depends(get_current_user)):
        return user

    @app.get(
        "/tasks", response_model=list[TaskResponse], dependencies=[Depends(get_current_user)]
    )
    def list_tasks(status: TaskStatus | None = None, session: Session = Depends(get_session)):
        return TaskRepository(session).list_tasks(status)

    @app.post(
        "/tasks",
        response_model=TaskResponse,
        status_code=201,
        dependencies=[Depends(get_current_user)],
    )
    def create_task(request: CreateTaskRequest, session: Session = Depends(get_session)):
        task = TaskRepository(session).create_task(request.title)
        session.commit()
        return task

    @app.get(
        "/tasks/{task_id}",
        response_model=TaskResponse,
        dependencies=[Depends(get_current_user)],
    )
    def get_task(task_id: int, repository: TaskRepository = Depends(get_repository)):
        task = repository.get(task_id)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        return task

    @app.patch(
        "/tasks/{task_id}/status",
        response_model=TaskResponse,
        dependencies=[Depends(get_current_user)],
    )
    def update_task_status(
        task_id: int, request: UpdateTaskStatusRequest, session: Session = Depends(get_session)
    ):
        task = TaskRepository(session).update_status(task_id, request.status)
        if task is None:
            raise HTTPException(status_code=404, detail="Task not found")
        session.commit()
        return task

    @app.get(
        "/summary", response_model=SummaryResponse, dependencies=[Depends(get_current_user)]
    )
    def summary(session: Session = Depends(get_session)):
        return summarize_tasks(TaskRepository(session).list_tasks())

    if FRONTEND_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

        @app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
        @app.api_route("/index.html", methods=["GET", "HEAD"], include_in_schema=False)
        def dashboard():
            return FileResponse(FRONTEND_DIST / "index.html")

        @app.api_route("/favicon.svg", methods=["GET", "HEAD"], include_in_schema=False)
        def favicon():
            return FileResponse(FRONTEND_DIST / "favicon.svg")

        @app.api_route("/icons.svg", methods=["GET", "HEAD"], include_in_schema=False)
        def icons():
            return FileResponse(FRONTEND_DIST / "icons.svg")

    return app


app = create_app()
