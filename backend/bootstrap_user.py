"""Optional first-user provisioning during container startup."""

import os
from base64 import b64decode, b64encode
from binascii import Error

from sqlalchemy.engine import Connection
from sqlalchemy.orm import Session

from backend.auth import DUMMY_PASSWORD_HASH
from backend.create_user import valid_username
from backend.repository import UserRepository


class BootstrapConfigurationError(Exception):
    """A fixed diagnostic that is safe to show in startup logs."""


def is_compatible_hash(encoded: str) -> bool:
    # Use the profile produced by the login hasher. Comparing the header and
    # lengths first bounds parsing and excludes different Argon2 cost settings.
    expected = DUMMY_PASSWORD_HASH.split("$")
    parts = encoded.split("$") if len(encoded) == len(DUMMY_PASSWORD_HASH) else []
    if len(parts) != len(expected) or parts[:-2] != expected[:-2] or parts[1] != "argon2id":
        return False

    for value, reference in zip(parts[-2:], expected[-2:]):
        if len(value) != len(reference):
            return False
        try:
            decoded = b64decode(value + "=" * (-len(value) % 4), validate=True)
        except (Error, ValueError):
            return False
        if b64encode(decoded).decode("ascii").rstrip("=") != value:
            return False
    return True


def bootstrap_user(connection: Connection) -> None:
    """Provision on the startup connection with its transaction lock held."""
    username = os.environ.pop("BOOTSTRAP_USERNAME", None)
    encoded = os.environ.pop("BOOTSTRAP_PASSWORD_HASH", None)
    if username is None and encoded is None:
        return
    if username is None or encoded is None:
        raise BootstrapConfigurationError(
            "BOOTSTRAP_USERNAME and BOOTSTRAP_PASSWORD_HASH must be set together."
        )
    try:
        username = valid_username(username)
    except ValueError:
        raise BootstrapConfigurationError("Invalid BOOTSTRAP_USERNAME.") from None
    if not is_compatible_hash(encoded):
        raise BootstrapConfigurationError(
            "Invalid BOOTSTRAP_PASSWORD_HASH. Generate it with "
            "python -m backend.generate_password_hash."
        )

    with Session(bind=connection) as session:
        UserRepository(session).create_first_user(username, encoded)
