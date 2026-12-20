from unittest.mock import ANY, patch

from backend.repository import TaskRepository
from postgres_fixture import PostgresApiTests, setUpModule


class ReadApiTests(PostgresApiTests):
    def setUp(self):
        super().setUp()
        self.tasks = self.insert_tasks(
            ("Confirm paper order", "pending"),
            ("Prepare school quotation", "in_progress"),
            ("Deliver printer cartridges", "done"),
            ("Call exercise-book supplier", "pending"),
        )
        self.client = self.make_client()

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
                            "Access-Control-Request-Headers": "Authorization, Content-Type",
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
        response = self.client.get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), self.tasks)

    def test_tasks_accept_each_supported_status(self):
        for status, expected_indexes in (
            ("pending", [0, 3]),
            ("in_progress", [1]),
            ("done", [2]),
        ):
            with self.subTest(status=status):
                response = self.client.get("/tasks", params={"status": status})
                self.assertEqual(response.status_code, 200)
                tasks = response.json()
                self.assertEqual(tasks, [self.tasks[index] for index in expected_indexes])
                self.assertTrue(all(task["status"] == status for task in tasks))

    def test_tasks_reject_unsupported_statuses(self):
        for status in ("cancelled", ""):
            with self.subTest(status=status):
                response = self.client.get("/tasks", params={"status": status})
                self.assertEqual(response.status_code, 422)

    def test_task_by_id_returns_matching_task(self):
        expected = self.tasks[1]
        task_id = expected["id"]
        with patch.object(
            TaskRepository, "get", autospec=True, side_effect=TaskRepository.get
        ) as lookup:
            response = self.client.get(f"/tasks/{task_id}")
        lookup.assert_called_once_with(ANY, task_id)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), expected)

    def test_task_by_id_returns_not_found_for_missing_task(self):
        missing_id = max(task["id"] for task in self.tasks) + 1
        response = self.client.get(f"/tasks/{missing_id}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Task not found"})

    def test_task_by_id_returns_not_found_for_out_of_range_id(self):
        for task_id in (-2147483649, 2147483648):
            with self.subTest(task_id=task_id):
                response = self.client.get(f"/tasks/{task_id}")
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json(), {"detail": "Task not found"})

    def test_task_by_id_reads_task_created_by_separate_app(self):
        created = self.client.post("/tasks", json={"title": "Persistent detail"})
        self.assertEqual(created.status_code, 201)
        task_id = created.json()["id"]
        self.assertIs(type(task_id), int)

        response = self.make_client().get(f"/tasks/{task_id}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"id": task_id, "title": "Persistent detail", "status": "pending"},
        )

    def test_task_by_id_rejects_noninteger_path(self):
        self.assertEqual(self.client.get("/tasks/invalid").status_code, 422)

    def test_summary(self):
        response = self.client.get("/summary")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"total": 4, "pending": 2, "in_progress": 1, "done": 1, "open": 3},
        )
