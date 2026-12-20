import unittest
from unittest.mock import MagicMock, patch

from backend.create_user import create_user, read_password


class CreateUserCliTests(unittest.TestCase):
    def test_interactive_password_uses_hidden_confirmation(self):
        with patch("backend.create_user.getpass.getpass", side_effect=["secret", "secret"]) as prompt:
            self.assertEqual(read_password(False), "secret")

        self.assertEqual(prompt.call_count, 2)

    def test_interactive_password_rejects_mismatched_confirmation(self):
        with patch("backend.create_user.getpass.getpass", side_effect=["one", "two"]):
            with self.assertRaisesRegex(ValueError, "Passwords do not match"):
                read_password(False)

    def test_create_user_normalizes_username_and_stores_only_hash(self):
        session = MagicMock()
        expected = MagicMock()
        with (
            patch("backend.create_user.hash_password", return_value="$argon2id$test") as hasher,
            patch("backend.create_user.UserRepository") as repository_type,
        ):
            repository_type.return_value.create_user.return_value = expected
            result = create_user(session, "  OWNER  ", "plain-password")

        self.assertIs(result, expected)
        hasher.assert_called_once_with("plain-password")
        repository_type.assert_called_once_with(session)
        repository_type.return_value.create_user.assert_called_once_with(
            "owner", "$argon2id$test"
        )


if __name__ == "__main__":
    unittest.main()
