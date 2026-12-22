"""ACC-01 token checks using a local signing key and no network."""

import time
import unittest
from unittest.mock import Mock

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from app.modules.access.keycloak import Keycloak


class AccessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.provider = Keycloak()
        self.key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self.provider.keys = Mock()
        self.provider.keys.get_signing_key_from_jwt.return_value.key = self.key.public_key()

    def token(self, **overrides: object) -> str:
        claims = {
            "iss": self.provider.issuer, "sub": "test-account", "aud": "prompt-api",
            "typ": "Bearer", "azp": "prompt-web", "iat": int(time.time()),
            "exp": int(time.time()) + 60, "realm_access": {"roles": ["user"]},
        }
        return jwt.encode({**claims, **overrides}, self.key, algorithm="RS256")

    def test_invalid_claims(self) -> None:
        for change in ({"exp": 1}, {"iss": "other"}, {"aud": "other"},
                       {"azp": "other"}, {"typ": "ID"}):
            with self.subTest(change=change), self.assertRaises(jwt.InvalidTokenError):
                self.provider.authenticate(self.token(**change))

    def test_wrong_signing_key(self) -> None:
        self.provider.keys.get_signing_key_from_jwt.return_value.key = (
            rsa.generate_private_key(public_exponent=65537, key_size=2048).public_key()
        )
        with self.assertRaises(jwt.InvalidSignatureError):
            self.provider.authenticate(self.token())

    def test_roles(self) -> None:
        with self.assertRaises(PermissionError):
            self.provider.authenticate(self.token(realm_access={"roles": ["unrelated"]}))
        account = self.provider.authenticate(self.token())
        self.assertEqual(account.subject, "test-account")
        self.assertFalse(account.admin)

    def test_route_permissions(self) -> None:
        from fastapi.testclient import TestClient
        from app.app import create_app

        app = create_app()
        app.state.keycloak = self.provider
        app.state.admin = Mock()
        app.state.admin.analytics.return_value = {}
        with TestClient(app) as client:
            for path, methods in app.openapi()["paths"].items():
                for method in methods:
                    with self.subTest(path=path, method=method):
                        self.assertEqual(client.request(method, path).status_code, 401)
            for claims, status in (
                ({"aud": "other"}, 401),
                ({"exp": 1}, 401),
                ({"realm_access": {"roles": ["other"]}}, 403),
                ({}, 403),
                ({"realm_access": {"roles": ["admin"]}}, 200),
            ):
                headers = {"Authorization": "Bearer " + self.token(**claims)}
                self.assertEqual(client.get("/admin/analytics", headers=headers).status_code, status)
