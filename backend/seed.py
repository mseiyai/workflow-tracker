from sqlalchemy import select, text
from sqlalchemy.orm import Session

from backend.database import database_engine
from backend.db_models import Task
from backend.tasks import load_tasks


def seed_tasks(session: Session) -> int:
    # Keep the emptiness check and insert atomic even if two seed commands overlap.
    session.execute(text("LOCK TABLE tasks IN SHARE ROW EXCLUSIVE MODE"))
    if session.scalar(select(Task.id).limit(1)) is not None:
        return 0

    tasks = [Task(title=row["title"], status=row["status"]) for row in load_tasks()]
    session.add_all(tasks)
    return len(tasks)


def main() -> None:
    engine = database_engine()
    try:
        with Session(engine) as session, session.begin():
            count = seed_tasks(session)
        print(f"Inserted {count} tasks." if count else "No tasks inserted.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
