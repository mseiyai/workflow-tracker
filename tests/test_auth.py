from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt

from backend.auth import (
    ALGORITHM,
    AUDIENCE,
    ISSUER,
    InvalidAccessTokenError,
    decode_access_token,
)
from backend.db_models import UserRecord
from postgres_fixture import (
    PostgresApiTests,
    TEST_PASSWORD,
    TEST_SECRET,
    TEST_USERNAME,
    setUpModule,
)


class AuthenticationApiTests(PostgresApiTests):
    def setUp(self):
        super().setUp()
        self.client = self.make_client(authenticated=False)

    def login(self, username=TEST_USERNAME, password=TEST_PASSWORD):
        return self.client.post(
            "/auth/token", data={"username": username, "password": password}
        )

    def bearer(self, token):
        return {"Authorization": f"Bearer {token}"}

    def test_login_normalizes_username_and_returns_30_minute_token(self):
        user_id = self.insert_user("Owner", TEST_PASSWORD)

        response = self.login("  OWNER  ")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["token_type"], "bearer")
        token = response.json()["access_token"]
        claims = jwt.decode(
            token,
            TEST_SECRET,
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            audience=AUDIENCE,
            options={"require": ["sub", "iss", "aud", "iat", "exp"]},
        )
        self.assertEqual(claims["sub"], f"user:{user_id}")
        self.assertEqual(claims["exp"] - claims["iat"], 30 * 60)
        with self.session_factory() as session:
            user = session.get(UserRecord, user_id)
            self.assertEqual(user.username, "owner")
            self.assertTrue(user.password_hash.startswith("$argon2"))
            self.assertNotEqual(user.password_hash, TEST_PASSWORD)

    def test_unknown_user_and_wrong_password_have_identical_errors(self):
        self.insert_user()

        unknown = self.login("unknown", "wrong")
        incorrect = self.login(TEST_USERNAME, "wrong")

        for response in (unknown, incorrect):
            self.assertEqual(response.status_code, 401)
            self.assertEqual(response.json(), {"detail": "Invalid username or password"})
            self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_unknown_user_performs_dummy_password_verification(self):
        with patch("backend.app.verify_password", return_value=False) as verify:
            response = self.login("unknown", "wrong")

        self.assertEqual(response.status_code, 401)
        verify.assert_called_once()
        self.assertEqual(verify.call_args.args[0], "wrong")
        self.assertTrue(verify.call_args.args[1].startswith("$argon2"))

    def test_me_returns_public_user_fields_only(self):
        self.insert_user()
        token = self.login().json()["access_token"]

        response = self.client.get("/auth/me", headers=self.bearer(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(), {"id": response.json()["id"], "username": TEST_USERNAME, "is_active": True}
        )
        self.assertNotIn("password_hash", response.json())

    def test_anonymous_task_and_summary_routes_return_bearer_challenge(self):
        for method, path, body in (
            (self.client.get, "/tasks", None),
            (self.client.get, "/tasks/1", None),
            (self.client.post, "/tasks", {"title": "Protected"}),
            (self.client.patch, "/tasks/1/status", {"status": "done"}),
            (self.client.get, "/summary", None),
        ):
            with self.subTest(path=path):
                response = method(path, json=body) if body is not None else method(path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_authenticated_task_request_succeeds(self):
        self.insert_user()
        token = self.login().json()["access_token"]

        response = self.client.get("/tasks", headers=self.bearer(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_expired_and_missing_claim_tokens_are_rejected(self):
        user_id = self.insert_user()
        now = datetime.now(timezone.utc)
        valid_claims = {
            "sub": f"user:{user_id}",
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=30),
        }
        tokens = [jwt.encode(valid_claims, TEST_SECRET, algorithm=ALGORITHM)]
        for claim in ("sub", "iss", "aud", "iat", "exp"):
            claims = {**valid_claims, "iat": now, "exp": now + timedelta(minutes=5)}
            claims.pop(claim)
            tokens.append(jwt.encode(claims, TEST_SECRET, algorithm=ALGORITHM))
        for claim, value in (("iss", "other-issuer"), ("aud", "other-audience")):
            claims = {**valid_claims, "iat": now, "exp": now + timedelta(minutes=5)}
            claims[claim] = value
            tokens.append(jwt.encode(claims, TEST_SECRET, algorithm=ALGORITHM))

        for token in tokens:
            with self.subTest(token=token):
                response = self.client.get("/auth/me", headers=self.bearer(token))
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_inactive_user_and_invalid_token_are_rejected(self):
        self.insert_user(is_active=False)
        self.assertEqual(self.login().status_code, 401)

        response = self.client.get("/auth/me", headers=self.bearer("not-a-token"))
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers["www-authenticate"], "Bearer")

    def test_decoder_rejects_tokens_signed_with_another_algorithm(self):
        now = datetime.now(timezone.utc)
        token = jwt.encode(
            {
                "sub": "user:1",
                "iss": ISSUER,
                "aud": AUDIENCE,
                "iat": now,
                "exp": now + timedelta(minutes=5),
            },
            "test-only-hs384-key-which-is-deliberately-longer-than-48-bytes",
            algorithm="HS384",
        )
        with patch.dict("os.environ", {"AUTH_SECRET_KEY": TEST_SECRET}):
            with self.assertRaises(InvalidAccessTokenError):
                decode_access_token(token)
