import contextlib
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from net.rest.AuthClient import AuthClient



class TestAuthLogging(unittest.TestCase):
    def test_login_preserves_wire_contract_without_printing_credentials_or_response(self):
        response = Mock(headers={"Authorization": "private-jwt"})
        response.json.return_value = {"id": "account-id", "firstName": "Example", "lastName": "User", "accountName": "account", "emailAddress": "example@example.invalid", "password": "private-password", "playerCharacterList": []}
        output = io.StringIO()
        with patch("net.rest.AuthClient.requests.post", return_value=response) as post, contextlib.redirect_stdout(output):
            client = AuthClient("http://auth")
            result = client.login("account", "private-password")
        post.assert_called_once_with("http://auth/api/auth/login", json={"accountName": "account", "password": "private-password"})
        self.assertEqual(result.accountName, "account")
        self.assertEqual(client.jwt_token, "private-jwt")
        self.assertEqual(output.getvalue(), "")

