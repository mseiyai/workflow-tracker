import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path
from time import monotonic, sleep

from sqlalchemy import create_engine, text

from postgres_fixture import parse_test_database_url, require_test_database


class ApiEntrypointTests(unittest.TestCase):
    def test_sigterm_cancels_migration_lock_wait(self):
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            self.skipTest("Set TEST_DATABASE_URL to run PostgreSQL integration tests")
        engine = create_engine(parse_test_database_url(url))
        self.addCleanup(engine.dispose)
        env = {
            **os.environ,
            "DATABASE_URL": url,
            "DATABASE_NAME": "",
            "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
        }
        root = Path(__file__).resolve().parents[1]
        lock_waiter = text(
            "SELECT EXISTS (SELECT 1 FROM pg_locks "
            "WHERE locktype = 'advisory' AND database = "
            "(SELECT oid FROM pg_database WHERE datname = current_database()) "
            "AND classid = 0 AND objid = 64841209 AND objsubid = 1 AND NOT granted)"
        )

        with engine.begin() as connection:
            require_test_database(connection.scalar(text("SELECT current_database()")))
            connection.execute(text("SELECT pg_advisory_xact_lock(64841209)"))
            process = subprocess.Popen(
                ["sh", "docker/api-entrypoint.sh", "false"],
                cwd=root,
                env=env,
                start_new_session=True,
            )
            try:
                deadline = monotonic() + 10
                while not connection.scalar(lock_waiter):
                    if process.poll() is not None or monotonic() >= deadline:
                        self.fail("Entrypoint did not reach the migration lock")
                    sleep(0.05)

                process.terminate()
                self.assertEqual(process.wait(timeout=5), 128 + signal.SIGTERM)
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=5)
