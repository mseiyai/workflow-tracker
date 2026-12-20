import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class FrontendAuthenticationTests(unittest.TestCase):
    def test_login_form_is_a_separate_component_with_safe_autocomplete(self):
        source = (ROOT / "frontend/src/LoginForm.tsx").read_text(encoding="utf-8")
        self.assertIn('autoComplete="username"', source)
        self.assertIn('autoComplete="current-password"', source)
        self.assertIn("Sign-in failed", source)

    def test_protected_unauthorized_responses_are_typed_and_sign_out(self):
        api = (ROOT / "frontend/src/api.ts").read_text(encoding="utf-8")
        app = (ROOT / "frontend/src/App.tsx").read_text(encoding="utf-8")
        self.assertIn("export class ApiError", api)
        self.assertIn("response.status", api)
        self.assertIn("isUnauthorized", app)
        self.assertIn("onSignOut", app)

    def test_tokens_are_not_persisted_or_logged(self):
        source = "\n".join(
            path.read_text(encoding="utf-8")
            for path in (ROOT / "frontend/src").glob("*.ts*")
        )
        for forbidden in (
            "localStorage",
            "sessionStorage",
            "indexedDB",
            "document.cookie",
            "console.log",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, source)


if __name__ == "__main__":
    unittest.main()
