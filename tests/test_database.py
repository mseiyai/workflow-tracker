import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable

from backend.database import Base, database_url
from backend.db_models import Task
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
        with patch.dict("os.environ", {"DATABASE_URL": url}):
            self.assertEqual(database_url(), url)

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
