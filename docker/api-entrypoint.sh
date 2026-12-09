#!/bin/sh
set -eu

exec python -c '
import os
import signal
import sys

from alembic import command
from alembic.config import Config

from sqlalchemy import text

from backend.database import database_engine


def stop(signum, _frame):
    raise SystemExit(128 + signum)


# Python is PID 1 during startup. Exit through the transaction on shutdown.
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

with database_engine().begin() as connection:
    connection.execute(text("SELECT pg_advisory_xact_lock(64841209)"))
    command.upgrade(Config("alembic.ini"), "head")

os.execvp(sys.argv[1], sys.argv[1:])
' "$@"
