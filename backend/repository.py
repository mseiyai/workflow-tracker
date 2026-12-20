from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.auth import normalize_username
from backend.db_models import Task as TaskRow
from backend.db_models import UserRecord
from backend.models import TaskStatus
from backend.store import Task


def _task_data(row: TaskRow) -> Task:
    return Task(id=row.id, title=row.title, status=row.status)


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_id(self, user_id: int) -> UserRecord | None:
        return self.session.get(UserRecord, user_id)

    def get_by_username(self, username: str) -> UserRecord | None:
        return self.session.scalar(
            select(UserRecord).where(UserRecord.username == normalize_username(username))
        )

    def create_first_user(self, username: str, password_hash: str) -> None:
        # Also serialize against writes from the independent create_user CLI.
        self.session.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))
        if self.session.scalar(select(UserRecord.id).limit(1)) is None:
            self.create_user(username, password_hash)

    def create_user(
        self, username: str, password_hash: str, *, is_active: bool = True
    ) -> UserRecord:
        user = UserRecord(
            username=normalize_username(username),
            password_hash=password_hash,
            is_active=is_active,
        )
        self.session.add(user)
        self.session.flush()
        return user


class TaskRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_tasks(self, status: TaskStatus | None = None) -> list[Task]:
        query = select(TaskRow).order_by(TaskRow.created_at, TaskRow.id)
        if status is not None:
            query = query.where(TaskRow.status == status)
        return [_task_data(row) for row in self.session.scalars(query)]

    def get(self, task_id: int) -> Task | None:
        row = self._find_row(task_id)
        return _task_data(row) if row is not None else None

    def create_task(self, title: str) -> Task:
        row = TaskRow(title=title, status="pending")
        self.session.add(row)
        self.session.flush()
        return _task_data(row)

    def update_status(self, task_id: int, status: TaskStatus) -> Task | None:
        row = self._find_row(task_id)
        if row is None:
            return None
        row.status = status
        self.session.flush()
        return _task_data(row)

    def _find_row(self, task_id: int) -> TaskRow | None:
        # The PostgreSQL tasks.id column is a signed 32-bit integer.
        if not -(2**31) <= task_id < 2**31:
            return None
        return self.session.get(TaskRow, task_id)
