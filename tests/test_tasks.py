import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path

from backend.tasks import filter_tasks


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class FilterTasksTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [
            {"id": 4, "title": "Restock paper", "status": "pending"},
            {"id": 2, "title": "Prepare quote", "status": "in_progress"},
            {"id": 3, "title": "Deliver notebooks", "status": "done"},
            {"id": 1, "title": "Confirm order", "status": "pending"},
        ]

    def test_no_status_returns_all_tasks_in_a_new_list(self):
        original = deepcopy(self.tasks)
        result = filter_tasks(self.tasks)
        self.assertEqual(result, original)
        self.assertIsNot(result, self.tasks)
        self.assertEqual(self.tasks, original)

    def test_supported_statuses_keep_only_matching_tasks_in_order(self):
        original = deepcopy(self.tasks)
        for status, indexes in (("pending", (0, 3)), ("in_progress", (1,)), ("done", (2,))):
            with self.subTest(status=status):
                result = filter_tasks(self.tasks, status)
                self.assertEqual(result, [original[index] for index in indexes])
                self.assertIsNot(result, self.tasks)
                self.assertEqual(self.tasks, original)

    def test_supported_status_with_no_matches_returns_empty_list(self):
        self.assertEqual(filter_tasks(self.tasks[:1], "done"), [])

    def test_unsupported_status_raises_value_error(self):
        for status in ("cancelled", ""):
            with self.subTest(status=status):
                with self.assertRaises(ValueError):
                    filter_tasks(self.tasks, status)

    def test_filter_preserves_source_order(self):
        tasks = [
            {"id": 9, "title": "First entered", "status": "pending"},
            {"id": 2, "title": "Second entered", "status": "pending"},
            {"id": 5, "title": "Completed", "status": "done"},
        ]

        result = filter_tasks(tasks, "pending")

        self.assertEqual([task["id"] for task in result], [9, 2])

class TasksCliTests(unittest.TestCase):
    def run_cli(self, *args, cwd=PROJECT_ROOT):
        entry_point = (
            ("-m", "backend.tasks") if cwd == PROJECT_ROOT else ("tasks.py",)
        )
        return subprocess.run(
            [sys.executable, *entry_point, *args],
            cwd=cwd,
            capture_output=True,
            text=True,
        )

    def test_no_option_prints_all_tasks(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "1 | pending | Confirm paper order",
                "2 | in_progress | Prepare school quotation",
                "3 | done | Deliver printer cartridges",
                "4 | pending | Call exercise-book supplier",
            ],
        )

    def test_status_option_prints_only_matching_tasks_from_backend_directory(self):
        result = self.run_cli("--status", "pending", cwd=PROJECT_ROOT / "backend")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "1 | pending | Confirm paper order",
                "4 | pending | Call exercise-book supplier",
            ],
        )

    def test_unsupported_status_is_rejected(self):
        result = self.run_cli("--status", "cancelled")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("cancelled", result.stderr)
