import os
import unittest
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, text
from sqlalchemy.engine import make_url

from backend.app import create_app
from backend.database import create_session_factory
from backend.auth import hash_password
from backend.db_models import Task, UserRecord
from backend.repository import UserRepository


TEST_PASSWORD = "test-only-password"
TEST_SECRET = "test-only-auth-secret-key-with-32-characters"
TEST_USERNAME = "test-owner"


def require_test_database(name):
    if not name or not name.endswith("_test") or name != "workflow_tracker_test":
        raise ValueError("Integration tests require workflow_tracker_test")


def parse_test_database_url(value):
    url = make_url(value)
    require_test_database(url.database)
    if url.get_backend_name() != "postgresql":
        raise ValueError("Integration tests require PostgreSQL")
    return url


def setUpModule():
    value = os.environ.get("TEST_DATABASE_URL")
    if not value:
        raise unittest.SkipTest("Set TEST_DATABASE_URL to run PostgreSQL integration tests")
    url = parse_test_database_url(value)
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            require_test_database(connection.scalar(text("SELECT current_database()")))
        # Migrate the validated test database even if Compose settings are inherited.
        with patch.dict(os.environ, {"DATABASE_URL": value, "DATABASE_NAME": ""}):
            command.upgrade(Config("alembic.ini"), "head")
    except BaseException:
        engine.dispose()
        raise
    unittest.addModuleCleanup(engine.dispose)
    PostgresApiTests.session_factory = create_session_factory(engine)


class PostgresApiTests(unittest.TestCase):
    def setUp(self):
        with self.session_factory.begin() as session:
            require_test_database(session.scalar(text("SELECT current_database()")))
            session.execute(delete(Task))
            session.execute(delete(UserRecord))

    def insert_tasks(self, *tasks):
        with self.session_factory.begin() as session:
            rows = [Task(title=title, status=status) for title, status in tasks]
            session.add_all(rows)
            session.flush()
            return [
                {"id": row.id, "title": row.title, "status": row.status} for row in rows
            ]

    def insert_user(self, username=TEST_USERNAME, password=TEST_PASSWORD, *, is_active=True):
        with self.session_factory.begin() as session:
            return UserRepository(session).create_user(
                username, hash_password(password), is_active=is_active
            ).id

    def make_client(self, *, authenticated=True):
        environment = patch.dict(os.environ, {"AUTH_SECRET_KEY": TEST_SECRET})
        environment.start()
        self.addCleanup(environment.stop)
        client = TestClient(create_app(session_factory=self.session_factory))
        self.addCleanup(client.close)
        if authenticated:
            with self.session_factory() as session:
                if UserRepository(session).get_by_username(TEST_USERNAME) is None:
                    self.insert_user()
            response = client.post(
                "/auth/token",
                data={"username": TEST_USERNAME, "password": TEST_PASSWORD},
            )
            if response.status_code != 200:
                raise AssertionError(f"Test login failed: {response.status_code} {response.text}")
            client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
        return client
