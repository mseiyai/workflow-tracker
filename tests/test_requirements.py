import re
import unittest
from pathlib import Path


class RequirementsTests(unittest.TestCase):
    def test_authentication_packages_are_direct_pinned_requirements(self):
        path = Path(__file__).resolve().parents[1] / "requirements.txt"
        requirements = path.read_text(encoding="utf-8")
        for package in ("pwdlib[argon2]", "PyJWT", "python-multipart"):
            with self.subTest(package=package):
                self.assertRegex(requirements, rf"(?im)^\s*{re.escape(package)}==")

    def test_optional_runtime_and_deployment_packages_are_not_direct_requirements(self):
        path = Path(__file__).resolve().parents[1] / "requirements.txt"
        requirements = path.read_text(encoding="utf-8")
        self.assertNotRegex(
            requirements, r"(?im)^\s*(?:uvloop|fastapi-cloud-cli)\b"
        )
