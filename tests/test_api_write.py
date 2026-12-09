from pathlib import Path

from postgres_fixture import PostgresApiTests, setUpModule


class WriteApiTests(PostgresApiTests):
    def setUp(self):
        super().setUp()
        self.initial_tasks = self.insert_tasks(
            ("Prepare quote", "in_progress"), ("Deliver paper", "done")
        )
        self.detail_path = f"/tasks/{self.initial_tasks[0]['id']}"
        self.status_path = f"{self.detail_path}/status"
        self.client = self.make_client()

    def test_create_trims_title_and_returns_pending_task_visible_to_reads(self):
        response = self.client.post("/tasks", json={"title": "  Restock paper  "})
        self.assertEqual(response.status_code, 201)
        task_id = response.json()["id"]
        self.assertIs(type(task_id), int)
        created = {"id": task_id, "title": "Restock paper", "status": "pending"}
        self.assertEqual(response.json(), created)
        self.assertEqual(self.client.get(f"/tasks/{task_id}").json(), created)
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

    def test_create_rejects_nul_in_title(self):
        response = self.client.post("/tasks", json={"title": "Paper\x00order"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"][0]["loc"], ["body", "title"])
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
            (self.client.patch, self.status_path, {"status": "done", "title": "New"}),
        ):
            with self.subTest(path=path):
                self.assertEqual(method(path, json=body).status_code, 422)
                self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_update_status_is_visible_to_all_reads(self):
        response = self.client.patch(self.status_path, json={"status": "done"})
        self.assertEqual(response.status_code, 200)
        updated = {**self.initial_tasks[0], "status": "done"}
        self.assertEqual(response.json(), updated)
        self.assertEqual(self.client.get(self.detail_path).json(), updated)
        expected = [updated, self.initial_tasks[1]]
        self.assertEqual(self.client.get("/tasks").json(), expected)
        self.assertEqual(self.client.get("/tasks?status=done").json(), expected)
        self.assertEqual(
            self.client.get("/summary").json(),
            {"total": 2, "pending": 0, "in_progress": 0, "done": 2, "open": 0},
        )

    def test_update_rejects_unsupported_status(self):
        response = self.client.patch(self.status_path, json={"status": "cancelled"})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get(self.detail_path).json(), self.initial_tasks[0])

    def test_update_missing_task_returns_not_found(self):
        response = self.client.patch("/tasks/0/status", json={"status": "done"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"detail": "Task not found"})
        self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_update_out_of_range_id_returns_not_found(self):
        for task_id in (-2147483649, 2147483648):
            with self.subTest(task_id=task_id):
                response = self.client.patch(f"/tasks/{task_id}/status", json={"status": "done"})
                self.assertEqual(response.status_code, 404)
                self.assertEqual(response.json(), {"detail": "Task not found"})
        self.assertEqual(self.client.get("/tasks").json(), self.initial_tasks)

    def test_generated_ids_are_unique(self):
        ids = [task["id"] for task in self.initial_tasks]
        for _ in range(2):
            response = self.client.post("/tasks", json={"title": "New task"})
            self.assertEqual(response.status_code, 201)
            ids.append(response.json()["id"])
        self.assertEqual(len(set(ids)), 4)
        self.assertEqual([task["id"] for task in self.client.get("/tasks").json()], ids)

    def test_post_and_patch_persist_across_app_instances(self):
        response = self.client.post("/tasks", json={"title": "Persistent task"})
        self.assertEqual(response.status_code, 201)
        created = response.json()
        path = f"/tasks/{created['id']}"
        new_client = self.make_client()
        detail = new_client.get(path)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json(), created)
        updated = new_client.patch(f"{path}/status", json={"status": "done"})
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.make_client().get(path).json(), {**created, "status": "done"})

    def test_writes_do_not_change_seed_file(self):
        path = Path(__file__).resolve().parents[1] / "data" / "tasks.json"
        before = path.read_bytes()
        client = self.client
        response = client.post("/tasks", json={"title": "New task"})
        self.assertEqual(response.status_code, 201)
        task_id = response.json()["id"]
        self.assertEqual(
            client.patch(f"/tasks/{task_id}/status", json={"status": "done"}).status_code,
            200,
        )
        self.assertEqual(path.read_bytes(), before)


class EmptyDatabaseTests(PostgresApiTests):
    def test_empty_database_starts_empty_and_accepts_first_task(self):
        client = self.make_client()
        self.assertEqual(client.get("/tasks").json(), [])
        self.assertEqual(client.get("/tasks?status=done").json(), [])
        self.assertEqual(
            client.get("/summary").json(),
            {"total": 0, "pending": 0, "in_progress": 0, "done": 0, "open": 0},
        )
        response = client.post("/tasks", json={"title": "First"})
        self.assertEqual(response.status_code, 201)
        self.assertIs(type(response.json()["id"]), int)
