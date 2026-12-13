import unittest
from unittest.mock import patch

from fastapi import HTTPException

from backend.routers.auth import TERMS_VERSION, register
from backend.schemas import RegisterRequest


class RegistrationConsentTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "full_name": "Test User",
            "email": "test@example.com",
            "phone": "7712345678",
            "password": "secure-password",
        }

    @patch("backend.routers.auth.sign_up")
    def test_register_without_accepted_terms_returns_consent_message(self, mock_sign_up):
        with self.assertRaises(HTTPException) as error:
            register(RegisterRequest(**self.payload))

        self.assertEqual(error.exception.status_code, 400)
        self.assertEqual(
            error.exception.detail,
            "Please agree to the Terms of Use and Privacy Policy to create an account.",
        )
        mock_sign_up.assert_not_called()

    @patch("backend.routers.auth.send_verification_email")
    @patch("backend.routers.auth.execute_returning")
    @patch("backend.routers.auth.sign_up")
    @patch("backend.routers.auth.fetch_one", return_value=None)
    def test_register_with_accepted_terms_saves_consent(self, _mock_fetch_one, mock_sign_up, mock_execute_returning, mock_send_verification):
        mock_sign_up.return_value = {"localId": "user-123", "idToken": "token-123"}
        mock_execute_returning.return_value = {"user_id": "user-123"}

        response = register(RegisterRequest(**self.payload, accepted_terms=True))

        self.assertEqual(response["message"], "Account created. Check your email to confirm it before logging in.")
        mock_sign_up.assert_called_once_with("test@example.com", "secure-password")
        saved = mock_execute_returning.call_args.args[1]
        self.assertEqual(saved[0], "user-123")
        self.assertTrue(saved[4])
        self.assertEqual(saved[5], TERMS_VERSION)
        mock_send_verification.assert_called_once_with("token-123")

    @patch("backend.routers.auth.sign_up")
    @patch("backend.routers.auth.fetch_one", return_value={"?column?": 1})
    def test_register_with_existing_phone_is_rejected_before_firebase(self, _mock_fetch_one, mock_sign_up):
        with self.assertRaises(HTTPException) as error:
            register(RegisterRequest(**self.payload, accepted_terms=True))

        self.assertEqual(error.exception.status_code, 409)
        mock_sign_up.assert_not_called()


if __name__ == "__main__":
    unittest.main()
