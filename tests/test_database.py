import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateTable

import postgres_fixture
from backend.database import Base, database_engine, database_url
from backend.db_models import Task, UserRecord
from backend.seed import seed_tasks
from postgres_fixture import parse_test_database_url


class DatabaseTests(unittest.TestCase):
    def test_integration_url_accepts_only_the_dedicated_postgresql_database(self):
        valid = "postgresql+psycopg:///workflow_tracker_test"
        self.assertEqual(parse_test_database_url(valid).database, "workflow_tracker_test")
        for url in (
            "postgresql+psycopg:///workflow_tracker",
            "postgresql+psycopg:///other_test",
            "postgresql+psycopg:///",
            "sqlite:///workflow_tracker_test",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_test_database_url(url)

    def test_url_is_required_from_environment(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "DATABASE_URL"):
                database_url()
        url = "postgresql+psycopg:///workflow_tracker"
        with patch.dict("os.environ", {"DATABASE_URL": url}, clear=True):
            self.assertEqual(database_url(), url)

    def test_managed_postgresql_urls_use_psycopg_driver(self):
        for scheme in ("postgresql", "postgres"):
            with self.subTest(scheme=scheme), patch.dict(
                "os.environ",
                {
                    "DATABASE_URL": (
                        f"{scheme}://workflow:secret@private-db:5432/workflow_tracker"
                        "?sslmode=require"
                    )
                },
                clear=True,
            ):
                url = make_url(database_url())

            self.assertEqual(url.drivername, "postgresql+psycopg")
            self.assertEqual(url.username, "workflow")
            self.assertEqual(url.password, "secret")
            self.assertEqual(url.host, "private-db")
            self.assertEqual(url.port, 5432)
            self.assertEqual(url.database, "workflow_tracker")
            self.assertEqual(url.query, {"sslmode": "require"})

    def test_database_name_override_is_applied_after_url_normalization(self):
        with patch.dict(
            "os.environ",
            {
                "DATABASE_URL": "postgresql://workflow@private-db:5432/original",
                "DATABASE_NAME": "orders?archive",
            },
            clear=True,
        ):
            url = make_url(database_url())

        self.assertEqual(url.drivername, "postgresql+psycopg")
        self.assertEqual(url.database, "orders?archive")

    def test_test_migrations_ignore_inherited_database_name(self):
        test_name = "workflow_tracker_test"
        env = {
            "TEST_DATABASE_URL": f"postgresql+psycopg:///{test_name}",
            "DATABASE_NAME": "workflow_tracker_dev_recovery",
        }

        def check_migration_target(_config, _revision):
            self.assertEqual(make_url(database_url()).database, test_name)

        with (
            patch.dict("os.environ", env, clear=True),
            patch.object(postgres_fixture, "create_engine") as create_engine,
            patch.object(postgres_fixture, "PostgresApiTests"),
            patch.object(postgres_fixture.unittest, "addModuleCleanup"),
            patch.object(
                postgres_fixture.command, "upgrade", side_effect=check_migration_target
            ) as upgrade,
        ):
            connection = create_engine.return_value.connect.return_value.__enter__.return_value
            connection.scalar.return_value = test_name
            postgres_fixture.setUpModule()
            upgrade.assert_called_once()

    def test_separate_database_name_is_passed_literally(self):
        with patch.dict(
            "os.environ",
            {
                "DATABASE_URL": "postgresql+psycopg://workflow_tracker@db:5432/",
                "DATABASE_NAME": "orders?archive",
            },
            clear=True,
        ):
            engine = database_engine()
        self.addCleanup(engine.dispose)

        _, parameters = engine.dialect.create_connect_args(engine.url)
        self.assertEqual(parameters["dbname"], "orders?archive")
        self.assertEqual(parameters["host"], "db")

    def test_task_schema_compiles_for_postgresql(self):
        table = Base.metadata.tables["tasks"]
        self.assertIs(Task.__table__, table)
        ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        self.assertIn("INTEGER GENERATED ALWAYS AS IDENTITY", ddl)
        self.assertIn("PRIMARY KEY (id)", ddl)
        self.assertIn("VARCHAR(120) NOT NULL", ddl)
        self.assertFalse(table.c.status.nullable)
        self.assertIn("CHECK (status IN ('pending', 'in_progress', 'done'))", ddl)
        self.assertEqual(
            [(index.name, list(index.columns.keys())) for index in table.indexes],
            [("ix_tasks_status", ["status"])],
        )

    def test_user_schema_compiles_for_postgresql(self):
        table = Base.metadata.tables["users"]
        self.assertIs(UserRecord.__table__, table)
        ddl = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        self.assertIn("INTEGER GENERATED ALWAYS AS IDENTITY", ddl)
        self.assertIn("VARCHAR(100) NOT NULL", ddl)
        self.assertIn("password_hash TEXT NOT NULL", ddl)
        self.assertIn("is_active BOOLEAN DEFAULT true NOT NULL", ddl)
        self.assertIn("CONSTRAINT uq_users_username UNIQUE (username)", ddl)

    def test_seed_uses_generated_ids_and_skips_nonempty_table(self):
        seed_file = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
        before = seed_file.read_bytes()
        session = MagicMock()
        session.scalar.side_effect = [None, 1]

        self.assertEqual(seed_tasks(session), 4)
        tasks = session.add_all.call_args.args[0]
        self.assertEqual(
            [(task.id, task.title, task.status) for task in tasks],
            [
                (None, "Confirm paper order", "pending"),
                (None, "Prepare school quotation", "in_progress"),
                (None, "Deliver printer cartridges", "done"),
                (None, "Call exercise-book supplier", "pending"),
            ],
        )
        with patch("backend.seed.load_tasks") as load_tasks:
            self.assertEqual(seed_tasks(session), 0)
            load_tasks.assert_not_called()
        self.assertEqual(session.add_all.call_count, 1)
        self.assertEqual(seed_file.read_bytes(), before)
