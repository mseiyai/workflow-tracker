import argparse
import getpass
import sys

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.auth import hash_password, normalize_username
from backend.database import database_engine
from backend.repository import UserRepository


def valid_username(value: str) -> str:
    username = normalize_username(value)
    if not username or len(username) > 100 or "\x00" in username:
        raise ValueError("Username must contain 1 to 100 characters")
    return username


def create_user(session: Session, username: str, password: str):
    normalized_username = valid_username(username)
    if not password:
        raise ValueError("Password must not be empty")
    return UserRepository(session).create_user(
        normalized_username, hash_password(password)
    )


def read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\r\n")
    password = getpass.getpass("Password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise ValueError("Passwords do not match")
    return password


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Workflow Tracker user.")
    parser.add_argument("username")
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read a disposable automation password from standard input.",
    )
    arguments = parser.parse_args()

    try:
        password = read_password(arguments.password_stdin)
        engine = database_engine()
        try:
            with Session(engine) as session, session.begin():
                user = create_user(session, arguments.username, password)
                username = user.username
        finally:
            engine.dispose()
    except IntegrityError:
        parser.exit(1, "User was not created: username already exists.\n")
    except ValueError as error:
        parser.exit(1, f"User was not created: {error}\n")

    print(f"Created user {username}.")


if __name__ == "__main__":
    main()
