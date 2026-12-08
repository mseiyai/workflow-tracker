import unittest
from copy import deepcopy

from backend.summary import summarize_tasks


class SummarizeTasksTests(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(
            summarize_tasks([]),
            {"total": 0, "pending": 0, "in_progress": 0, "done": 0, "open": 0},
        )

    def test_all_three_statuses(self):
        tasks = [
            {"id": 1, "title": "Confirm order", "status": "pending"},
            {"id": 2, "title": "Prepare quote", "status": "in_progress"},
            {"id": 3, "title": "Deliver notebooks", "status": "done"},
            {"id": 4, "title": "Restock paper", "status": "pending"},
        ]
        original = deepcopy(tasks)

        self.assertEqual(
            summarize_tasks(tasks),
            {"total": 4, "pending": 2, "in_progress": 1, "done": 1, "open": 3},
        )
        self.assertEqual(tasks, original)

    def test_all_done(self):
        tasks = [{"status": "done"}, {"status": "done"}]

        self.assertEqual(
            summarize_tasks(tasks),
            {
                "total": 2,
                "pending": 0,
                "in_progress": 0,
                "done": 2,
                "open": 0,
            },
        )