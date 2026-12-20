#!/bin/sh
set -eu

exec python -c '
import os
import signal
import sys

from alembic import command
from alembic.config import Config

from sqlalchemy import text

from backend.bootstrap_user import BootstrapConfigurationError, bootstrap_user
from backend.database import database_engine


def stop(signum, _frame):
    raise SystemExit(128 + signum)


# Python is PID 1 during startup. Exit through the transaction on shutdown.
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

try:
    # Use a fresh read snapshot after acquiring the advisory and table locks.
    with database_engine().execution_options(isolation_level="READ COMMITTED").begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(64841209)"))
        command.upgrade(Config("alembic.ini"), "head")
        bootstrap_user(connection)
except BootstrapConfigurationError as error:
    sys.exit(str(error))
except Exception:
    # Driver messages can contain connection details or failed row values.
    sys.exit("Database startup failed. Check database configuration, migrations, and permissions.")

os.execvp(sys.argv[1], sys.argv[1:])
' "$@"
