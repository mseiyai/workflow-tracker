import unittest
from contextlib import nullcontext
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.auth import create_access_token


TEST_SECRET = "test-only-auth-secret-key-with-32-characters"


class AuthenticationContractTests(unittest.TestCase):
    def make_client(self):
        session = MagicMock()
        session.scalar.return_value = None

        def session_factory():
            return nullcontext(session)

        environment = patch.dict("os.environ", {"AUTH_SECRET_KEY": TEST_SECRET}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        client = TestClient(create_app(session_factory=session_factory))
        self.addCleanup(client.close)
        return client

    def test_token_route_accepts_form_credentials(self):
        response = self.make_client().post(
            "/auth/token",
            data={"username": "owner", "password": "incorrect"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json(), {"detail": "Invalid username or password"})
        self.assertEqual(response.headers.get("www-authenticate"), "Bearer")

    def test_task_routes_require_a_bearer_token(self):
        client = self.make_client()

        for method, path, body in (
            (client.get, "/tasks", None),
            (client.get, "/tasks/1", None),
            (client.post, "/tasks", {"title": "Protected"}),
            (client.patch, "/tasks/1/status", {"status": "done"}),
            (client.get, "/summary", None),
            (client.get, "/auth/me", None),
        ):
            with self.subTest(path=path):
                response = method(path, json=body) if body is not None else method(path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers.get("www-authenticate"), "Bearer")

    def test_operational_and_api_documentation_routes_remain_public(self):
        client = self.make_client()

        for path in ("/health", "/version", "/docs", "/openapi.json"):
            with self.subTest(path=path):
                self.assertEqual(client.get(path).status_code, 200)

    def test_signing_secret_has_no_fallback(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "AUTH_SECRET_KEY"):
                create_access_token(1)


if __name__ == "__main__":
    unittest.main()
