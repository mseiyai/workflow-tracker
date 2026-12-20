"""Generate an Argon2id hash locally for first-user provisioning."""

import sys
import warnings
from getpass import GetPassWarning

from backend.auth import hash_password
from backend.create_user import read_password


def main() -> None:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = read_password(False)
        if not password:
            raise ValueError("Password must not be empty.")
    except (EOFError, GetPassWarning, KeyboardInterrupt):
        print("Password entry requires an interactive terminal with hidden input.", file=sys.stderr)
        raise SystemExit(1) from None
    except ValueError as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from None

    print(hash_password(password))


if __name__ == "__main__":
    main()
