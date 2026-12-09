import unittest
from pathlib import Path


class RequirementsTests(unittest.TestCase):
    def test_optional_runtime_and_deployment_packages_are_not_direct_requirements(self):
        path = Path(__file__).resolve().parents[1] / "requirements.txt"
        requirements = path.read_text(encoding="utf-8")
        self.assertNotRegex(
            requirements, r"(?im)^\s*(?:uvloop|fastapi-cloud-cli)\b"
        )
