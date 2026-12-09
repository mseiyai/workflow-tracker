import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.tasks import load_tasks


class ReadApiTests(unittest.TestCase):
    def setUp(self):
        self.client = self.make_client(load_tasks())

    def make_client(self, tasks):
        client = TestClient(create_app(initial_tasks=tasks))
        self.addCleanup(client.close)
        return client

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_dashboard_cors_allows_only_local_vite_origins(self):
        for path in ("/tasks", "/summary"):
            for origin, allowed_origin in (
                ("http://localhost:5173", "http://localhost:5173"),
                ("http://127.0.0.1:5173", "http://127.0.0.1:5173"),
                ("http://localhost:5174", None),
                ("https://example.com", None),
            ):
                with self.subTest(path=path, origin=origin):
                    response = self.client.get(path, headers={"Origin": origin})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(
                        response.headers.get("access-control-allow-origin"),
                        allowed_origin,
                    )

    def test_cors_preflight_permits_only_get_post_and_patch(self):
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173", "https://example.com"):
            for method in ("GET", "POST", "PATCH", "DELETE"):
                with self.subTest(origin=origin, method=method):
                    response = self.client.options(
                        "/tasks/2/status" if method == "PATCH" else "/tasks",
                        headers={
                            "Origin": origin,
                            "Access-Control-Request-Method": method,
                            "Access-Control-Request-Headers": "Content-Type",
                        },
                    )
                    allowed_origin = origin != "https://example.com"
                    self.assertEqual(
                        response.status_code, 200 if allowed_origin and method != "DELETE" else 400
                    )
                    self.assertEqual(
                        response.headers.get("access-control-allow-origin"),
                        origin if allowed_origin else None,
                    )
                    self.assertEqual(
                        response.headers["access-control-allow-methods"], "GET, POST, PATCH"
                    )

    def test_tasks_preserve_source_order(self):
        expected = [
            {"id": 9, "title": "First entered", "status": "pending"},
            {"id": 2, "title": "Second entered", "status": "done"},
        ]
        response = self.make_client(expected).get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)

    def test_tasks_accept_each_supported_status(self):
        for status, expected_ids in (
            ("pending", [1, 4]),
            ("in_progress", [2]),
            ("done", [3]),
        ):
            with self.subTest(status=status):
                response = self.client.get("/tasks", params={"status": status})
                self.assertEqual(response.status_code, 200)
                tasks = response.json()
                self.assertEqual([task["id"] for task in tasks], expected_ids)
                self.assertTrue(all(task["status"] == status for task in tasks))

    def test_tasks_reject_unsupported_statuses(self):
        for status in ("cancelled", ""):
            with self.subTest(status=status):
                response = self.client.get("/tasks", params={"status": status})
                self.assertEqual(response.status_code, 422)

    def test_task_by_id_returns_matching_task(self):
        response = self.client.get("/tasks/2")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": 2, "title": "Prepare school quotation", "status": "in_progress"},
        )

    def test_task_by_id_returns_not_found_for_missing_task(self):
        response = self.client.get("/tasks/999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Task not found"})

    def test_summary(self):
        response = self.client.get("/summary")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"total": 4, "pending": 2, "in_progress": 1, "done": 1, "open": 3},
        )
