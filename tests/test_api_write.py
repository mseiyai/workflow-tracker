import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.tasks import load_tasks


class WriteApiTests(unittest.TestCase):
    def setUp(self):
        self.initial_tasks = [
            {"id": 9, "title": "Prepare quote", "status": "in_progress"},
            {"id": 2, "title": "Deliver paper", "status": "done"},
        ]
        self.client = self.make_client(self.initial_tasks)

    def make_client(self, tasks):
        client = TestClient(create_app(initial_tasks=tasks))
        self.addCleanup(client.close)
        return client

    def test_create_trims_title_and_returns_pending_task_visible_to_reads(self):
        response = self.client.post("/tasks", json={"title": "  Restock paper  "})
        self.assertEqual(response.status_code, 201)
        created = {"id": 10, "title": "Restock paper", "status": "pending"}
        self.assertEqual(response.json(), created)
        self.assertEqual(self.client.get("/tasks/10").json(), created)
        self.assertEqual(self.client.get("/tasks").json(), [*self.initial_tasks, created])
        self.assertEqual(self.client.get("/tasks?status=pending").json(), [created])
        self.assertEqual(
            self.client.get("/summary").json(),
            {"total": 3, "pending": 1, "in_progress": 1, "done": 1, "open": 2},
        )

    def test_create_rejects_blank_title(self):
        response = self.client.post("/tasks", json={"title": " \t\n "})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_create_validates_title_length_after_trimming(self):
        title = "a" * 120
        response = self.client.post("/tasks", json={"title": title + "a"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)
        response = self.client.post("/tasks", json={"title": f" {title} "})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["title"], title)

    def test_both_write_routes_reject_unexpected_fields(self):
        for method, path, body in (
            (self.client.post, "/tasks", {"title": "New", "id": 100}),
            (self.client.patch, "/tasks/9/status", {"status": "done", "title": "New"}),
        ):
            with self.subTest(path=path):
                self.assertEqual(method(path, json=body).status_code, 422)
                self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_update_status_is_visible_to_all_reads(self):
        response = self.client.patch("/tasks/9/status", json={"status": "done"})
        self.assertEqual(response.status_code, 200)
        updated = {**self.initial_tasks[0], "status": "done"}
        self.assertEqual(response.json(), updated)
        self.assertEqual(self.client.get("/tasks/9").json(), updated)
        expected = [updated, self.initial_tasks[1]]
        self.assertEqual(self.client.get("/tasks").json(), expected)
        self.assertEqual(self.client.get("/tasks?status=done").json(), expected)
        self.assertEqual(
            self.client.get("/summary").json(),
            {"total": 2, "pending": 0, "in_progress": 0, "done": 2, "open": 0},
        )

    def test_update_rejects_unsupported_status(self):
        response = self.client.patch("/tasks/9/status", json={"status": "cancelled"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/tasks/9").json(), self.initial_tasks[0])

    def test_update_missing_task_returns_not_found(self):
        response = self.client.patch("/tasks/99/status", json={"status": "done"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Task not found"})
        self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_explicit_empty_seed_starts_empty(self):
        client = self.make_client([])
        self.assertEqual(client.get("/tasks").json(), [])
        self.assertEqual(
            client.get("/summary").json(),
            {"total": 0, "pending": 0, "in_progress": 0, "done": 0, "open": 0},
        )
        response = client.post("/tasks", json={"title": "First"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["id"], 1)

    def test_ids_are_unique_and_apps_have_isolated_state(self):
        other_client = self.make_client(self.initial_tasks)
        for expected_id in (10, 11):
            response = self.client.post("/tasks", json={"title": "New task"})
            self.assertEqual(response.status_code, 201)
            self.assertEqual(response.json()["id"], expected_id)
        self.assertEqual(
            self.client.patch("/tasks/9/status", json={"status": "pending"}).status_code,
            200,
        )
        ids = [task["id"] for task in self.client.get("/tasks").json()]
        self.assertEqual(ids, [9, 2, 10, 11])
        self.assertEqual(other_client.get("/tasks").json(), self.initial_tasks)
        self.assertEqual(self.initial_tasks[0]["status"], "in_progress")

    def test_writes_do_not_change_seed_file(self):
        path = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
        before = path.read_bytes()
        client = self.make_client(load_tasks())
        response = client.post("/tasks", json={"title": "New task"})
        self.assertEqual(response.status_code, 201)
        task_id = response.json()["id"]
        self.assertEqual(
            client.patch(f"/tasks/{task_id}/status", json={"status": "done"}).status_code,
            200,
        )
        self.assertEqual(path.read_bytes(), before)
