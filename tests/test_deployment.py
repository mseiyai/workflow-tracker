import os
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app import create_app


TEST_SECRET = "test-only-auth-secret-key-with-32-characters"


class DeploymentApiTests(unittest.TestCase):
    def test_version_uses_short_render_commit_and_local_fallback(self):
        for commit, expected in (
            ("0123456789abcdef", "0123456789ab"),
            (None, "local"),
        ):
            with self.subTest(commit=commit):
                environment = {} if commit is None else {"RENDER_GIT_COMMIT": commit}
                environment["AUTH_SECRET_KEY"] = TEST_SECRET
                with patch.dict(os.environ, environment, clear=True):
                    with TestClient(create_app()) as client:
                        response = client.get("/version")

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"version": expected})

    def test_frontend_is_mounted_after_api_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            frontend_dist = Path(directory)
            (frontend_dist / "index.html").write_text(
                "<!doctype html><title>Workflow Tracker</title>", encoding="utf-8"
            )
            assets = frontend_dist / "assets"
            assets.mkdir()
            (assets / "app.js").write_text("console.log('ready')", encoding="utf-8")
            for filename in ("favicon.svg", "icons.svg"):
                (frontend_dist / filename).write_text("<svg />", encoding="utf-8")

            with patch("backend.app.FRONTEND_DIST", frontend_dist):
                def session_factory():
                    return nullcontext(MagicMock())

                with patch.dict(os.environ, {"AUTH_SECRET_KEY": TEST_SECRET}), TestClient(
                    create_app(session_factory=session_factory)
                ) as client:
                    index = client.get("/")
                    asset = client.get("/assets/app.js")
                    for filename in ("favicon.svg", "icons.svg"):
                        self.assertEqual(client.get(f"/{filename}").text, "<svg />")
                    health = client.get("/health")
                    invalid_task = client.get("/tasks/not-an-integer")

        self.assertEqual(index.status_code, 200)
        self.assertIn("Workflow Tracker", index.text)
        self.assertEqual(asset.status_code, 200)
        self.assertEqual(asset.text, "console.log('ready')")
        self.assertEqual(health.json(), {"status": "ok"})
        self.assertEqual(invalid_task.status_code, 401)
        self.assertEqual(invalid_task.headers["www-authenticate"], "Bearer")
        self.assertEqual(invalid_task.headers["content-type"], "application/json")

    def test_frontend_preserves_api_redirects_and_method_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            frontend_dist = Path(directory)
            (frontend_dist / "assets").mkdir()
            with patch("backend.app.FRONTEND_DIST", frontend_dist):
                with patch.dict(os.environ, {"AUTH_SECRET_KEY": TEST_SECRET}), TestClient(
                    create_app(), follow_redirects=False
                ) as client:
                    for method, path in (("GET", "/health"), ("POST", "/tasks"), ("GET", "/docs")):
                        with self.subTest(method=method, path=path):
                            response = client.request(method, f"{path}/")
                            self.assertEqual(response.status_code, 307)
                            self.assertEqual(response.headers["location"], f"http://testserver{path}")

                    response = client.delete("/tasks")
                    self.assertEqual(response.status_code, 405)
                    self.assertIn("GET", response.headers.get("allow", ""))


if __name__ == "__main__":
    unittest.main()
