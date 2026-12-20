import os
import subprocess
import sys
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from getpass import GetPassWarning
from io import StringIO
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import patch

from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from backend.auth import hash_password, verify_password
from backend.db_models import UserRecord
from postgres_fixture import PostgresApiTests, TEST_PASSWORD, setUpModule


ROOT = Path(__file__).resolve().parents[1]
SERVICE_PROBE = [
    sys.executable, "-O", "-c",
    """
import os

if "BOOTSTRAP_USERNAME" in os.environ or "BOOTSTRAP_PASSWORD_HASH" in os.environ:
    raise SystemExit("Provisioning credentials reached the launched service")
print("service started")
""",
]
ENTRYPOINT = ["sh", "docker/api-entrypoint.sh", *SERVICE_PROBE]


class ServiceProbeTests(unittest.TestCase):
    def test_checks_each_provisioning_credential_with_assertions_disabled(self):
        for name in ("BOOTSTRAP_USERNAME", "BOOTSTRAP_PASSWORD_HASH"):
            with self.subTest(name=name):
                result = subprocess.run(
                    SERVICE_PROBE, env={name: ""}, capture_output=True, text=True, timeout=5,
                )
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stdout == "", "Unexpected service probe output")
                self.assertTrue(
                    result.stderr.strip() == "Provisioning credentials reached the launched service",
                    "Unexpected service probe diagnostic",
                )


class GeneratePasswordHashTests(unittest.TestCase):
    def test_confirmed_password_outputs_only_a_matching_hash(self):
        from backend.generate_password_hash import main

        stdout, stderr = StringIO(), StringIO()
        with (
            patch("backend.create_user.getpass.getpass", side_effect=[TEST_PASSWORD] * 2) as prompt,
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            main()
        self.assertEqual(prompt.call_count, 2)
        self.assertEqual(stderr.getvalue(), "")
        lines = stdout.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("$argon2id$"))
        self.assertTrue(verify_password(TEST_PASSWORD, lines[0]))

    def test_mismatch_empty_or_unavailable_hidden_input_emits_no_hash(self):
        from backend.generate_password_hash import main

        for case in ([TEST_PASSWORD, "different"], ["", ""], GetPassWarning()):
            stdout, stderr = StringIO(), StringIO()
            with (
                patch("backend.create_user.getpass.getpass", side_effect=case),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
                self.assertRaises(SystemExit) as exit_status,
            ):
                main()
            self.assertEqual(exit_status.exception.code, 1)
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(TEST_PASSWORD in stderr.getvalue())


class BootstrapStartupTests(PostgresApiTests):
    def setUp(self):
        super().setUp()
        self.encoded = hash_password(TEST_PASSWORD)
        self.env = {
            **os.environ,
            "DATABASE_URL": os.environ["TEST_DATABASE_URL"],
            "DATABASE_NAME": "",
            "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
        }
        self.env.pop("BOOTSTRAP_USERNAME", None)
        self.env.pop("BOOTSTRAP_PASSWORD_HASH", None)

    def run_startup(self, **settings):
        return subprocess.run(
            ENTRYPOINT, cwd=ROOT, env={**self.env, **settings},
            capture_output=True, text=True, timeout=15,
        )

    def provision(self, username="  Owner  "):
        result = self.run_startup(
            BOOTSTRAP_USERNAME=username, BOOTSTRAP_PASSWORD_HASH=self.encoded
        )
        self.assertEqual(result.returncode, 0, "Provisioning startup failed")
        self.assertTrue(result.stdout.strip() == "service started", "Unexpected startup output")

    def users(self):
        with self.session_factory() as session:
            return [
                (user.id, user.username, user.password_hash, user.is_active)
                for user in session.scalars(select(UserRecord).order_by(UserRecord.id))
            ]

    def assert_safe_failure(self, result, message):
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(message in result.stderr, f"Expected diagnostic: {message}")
        for secret in (self.encoded, TEST_PASSWORD, self.env["DATABASE_URL"]):
            self.assertFalse(secret in output, "Startup output contains a secret")
        self.assertFalse("Traceback" in output, "Startup exposed a traceback")
        self.assertFalse("service started" in output, "Service started after a bootstrap error")
        self.assertEqual(len(self.users()), 0)

    def test_unset_config_continues(self):
        self.assertEqual(self.run_startup().returncode, 0)
        self.assertEqual(len(self.users()), 0)

    def test_unrelated_bootstrap_variable_does_not_block_startup(self):
        result = self.run_startup(BOOTSTRAP_UNRELATED_TEST="disposable")
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout.strip() == "service started", "Unexpected startup output")
        self.assertEqual(len(self.users()), 0)

    def test_incomplete_config_stops_without_echoing_values(self):
        for settings in (
            {"BOOTSTRAP_USERNAME": "owner"},
            {"BOOTSTRAP_PASSWORD_HASH": self.encoded},
        ):
            with self.subTest(variable=next(iter(settings))):
                self.assert_safe_failure(self.run_startup(**settings), "must be set together")

    def test_invalid_usernames_stop_startup(self):
        for username in ("", "   ", "a" * 101):
            with self.subTest(length=len(username)):
                self.assert_safe_failure(self.run_startup(
                    BOOTSTRAP_USERNAME=username, BOOTSTRAP_PASSWORD_HASH=self.encoded
                ), "Invalid BOOTSTRAP_USERNAME")

    def test_invalid_hashes_stop_startup_without_echoing_values(self):
        for index, value in enumerate((
            "", TEST_PASSWORD, self.encoded.replace("argon2id", "argon2i"),
            self.encoded[:-2], self.encoded[:-1] + "!",
            self.encoded.replace("m=", "m=9"),
        )):
            with self.subTest(case=index):
                self.assert_safe_failure(self.run_startup(
                    BOOTSTRAP_USERNAME="owner", BOOTSTRAP_PASSWORD_HASH=value,
                ), "Invalid BOOTSTRAP_PASSWORD_HASH")

    def test_initial_user_can_log_in_and_tasks_remain_unchanged(self):
        tasks = self.insert_tasks(("Existing quotation", "pending"))
        self.provision()
        users = self.users()
        self.assertEqual(len(users), 1)
        self.assertEqual((users[0][1], users[0][3]), ("owner", True))
        self.assertTrue(users[0][2] == self.encoded, "Stored hash differs")
        client = self.make_client(authenticated=False)
        login = client.post("/auth/token", data={"username": "owner", "password": TEST_PASSWORD})
        self.assertEqual(login.status_code, 200)
        response = client.get("/tasks", headers={
            "Authorization": f"Bearer {login.json()['access_token']}",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), tasks)
        self.assertEqual(self.run_startup().returncode, 0)
        login = self.make_client(authenticated=False).post(
            "/auth/token", data={"username": "owner", "password": TEST_PASSWORD}
        )
        self.assertEqual(login.status_code, 200)

    def test_repeated_startup_does_not_duplicate_users(self):
        self.provision()
        self.provision()
        self.assertEqual(len(self.users()), 1)

    def test_existing_active_and_inactive_users_remain_unchanged(self):
        for active in (True, False):
            with self.subTest(active=active):
                super().setUp()
                user_id = self.insert_user("existing", password="different-test-password",
                                           is_active=active)
                before = self.users()
                self.provision("existing")
                self.provision("another")
                after = self.users()
                self.assertEqual(len(after), 1)
                self.assertEqual((after[0][0], after[0][1], after[0][3]),
                                 (user_id, "existing", active))
                self.assertTrue(after[0][2] == before[0][2], "Existing hash changed")

    def test_database_error_is_redacted(self):
        url = make_url(self.env["DATABASE_URL"]).update_query_dict({
            "options": "-c default_transaction_read_only=on",
        })
        self.assert_safe_failure(self.run_startup(
            DATABASE_URL=url.render_as_string(hide_password=False),
            BOOTSTRAP_USERNAME="owner", BOOTSTRAP_PASSWORD_HASH=self.encoded,
        ), "Database startup failed")

    def test_concurrent_startups_wait_on_migration_lock_and_create_one_user(self):
        engine = self.session_factory.kw["bind"]
        with ExitStack() as processes:
            # In addition to racing with each other, both processes must wait
            # for the original migration lock before even inspecting users.
            with engine.begin() as connection:
                connection.execute(text("SELECT pg_advisory_xact_lock(64841209)"))
                startups = [
                    processes.enter_context(subprocess.Popen(
                        ENTRYPOINT, cwd=ROOT, env={
                            **self.env, "BOOTSTRAP_USERNAME": username,
                            "BOOTSTRAP_PASSWORD_HASH": self.encoded,
                        }, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    ))
                    for username in ("first", "second")
                ]
                for process in startups:
                    processes.callback(self.kill_if_running, process)
                deadline = monotonic() + 8
                while connection.scalar(text(
                    "SELECT count(*) FROM pg_locks WHERE locktype = 'advisory' "
                    "AND database = (SELECT oid FROM pg_database WHERE datname = current_database()) "
                    "AND classid = 0 AND objid = 64841209 AND objsubid = 1 AND NOT granted"
                )) != 2:
                    if monotonic() >= deadline or any(p.poll() is not None for p in startups):
                        self.fail("Both startups must wait on the migration lock")
                    sleep(0.05)
                self.assertEqual(len(self.users()), 0)
            for process in startups:
                process.communicate(timeout=15)
                self.assertEqual(process.returncode, 0, "Concurrent provisioning startup failed")
        users = self.users()
        self.assertEqual(len(users), 1)
        self.assertIn(users[0][1], ("first", "second"))

    @staticmethod
    def kill_if_running(process):
        if process.poll() is None:
            process.kill()
