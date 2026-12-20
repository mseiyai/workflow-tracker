from datetime import datetime, timedelta, timezone
import os

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash


ALGORITHM = "HS256"
ISSUER = "workflow-tracker"
AUDIENCE = "workflow-tracker-api"
ACCESS_TOKEN_MINUTES = 30

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("workflow-tracker-dummy-password")


class InvalidAccessTokenError(Exception):
    pass


def normalize_username(username: str) -> str:
    return username.strip().casefold()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    encoded_password: str,
) -> bool:
    return password_hash.verify(
        plain_password,
        encoded_password,
    )


def get_secret_key() -> str:
    secret = os.getenv("AUTH_SECRET_KEY")

    if secret is None or len(secret) < 32:
        raise RuntimeError(
            "AUTH_SECRET_KEY must contain at least 32 characters"
        )

    return secret


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": f"user:{user_id}",
        "iss": ISSUER,
        "aud": AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }

    return jwt.encode(
        payload,
        get_secret_key(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(
            token,
            get_secret_key(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={
                "require": [
                    "sub",
                    "iss",
                    "aud",
                    "iat",
                    "exp",
                ],
            },
        )

        subject = payload["sub"]

        if not isinstance(subject, str):
            raise InvalidAccessTokenError

        if not subject.startswith("user:"):
            raise InvalidAccessTokenError

        user_id = int(subject.removeprefix("user:"))

        if user_id <= 0:
            raise InvalidAccessTokenError

        return user_id

    except (InvalidTokenError, KeyError, ValueError, TypeError) as error:
        raise InvalidAccessTokenError from error
