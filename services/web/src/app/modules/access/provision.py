"""Provision a read-only directory client for new and existing Compose realms."""

import os
from pathlib import Path

import httpx


def provision() -> None:
    host = "http://keycloak:8080"
    token = httpx.post(
        f"{host}/realms/master/protocol/openid-connect/token",
        data={
            "client_id": "admin-cli",
            "grant_type": "password",
            "username": "admin",
            "password": os.environ["KEYCLOAK_ADMIN_PASSWORD"],
        },
    ).raise_for_status().json()["access_token"]
    with httpx.Client(
        base_url=f"{host}/admin/realms/prompt-manager/",
        headers={"Authorization": f"Bearer {token}"},
    ) as api:
        def clients(name: str) -> list[dict]:
            return api.get("clients", params={"clientId": name}).raise_for_status().json()

        web = clients("prompt-web")[0]
        attributes = web.get("attributes") or {}
        if attributes.get("login_theme") != "prompthive":
            api.put(f"clients/{web['id']}", json={
                **web,
                "attributes": {**attributes, "login_theme": "prompthive"},
            }).raise_for_status()

        # Expose verification without adding the email address to prompt-web tokens.
        if not any(m.get("config", {}).get("claim.name") == "email_verified"
                   for m in web.get("protocolMappers", [])):
            api.post(f"clients/{web['id']}/protocol-mappers/models", json={
                "name": "Verified account",
                "protocol": "openid-connect",
                "protocolMapper": "oidc-usermodel-property-mapper",
                "config": {"user.attribute": "emailVerified", "claim.name": "email_verified",
                           "jsonType.label": "boolean", "access.token.claim": "true"},
            }).raise_for_status()

        name = "prompt-directory"
        if not clients(name):
            api.post("clients", json={
                "clientId": name,
                "publicClient": False,
                "standardFlowEnabled": False,
                "directAccessGrantsEnabled": False,
                "serviceAccountsEnabled": True,
            }).raise_for_status()
        client = clients(name)[0]
        if client["publicClient"] or not client["serviceAccountsEnabled"]:
            raise RuntimeError("Expected a confidential directory service account")
        path = f"clients/{client['id']}"
        scopes = api.get("client-scopes").raise_for_status().json()
        audience = next(scope["id"] for scope in scopes if scope["name"] == "kc-admin-api")
        api.put(f"{path}/default-client-scopes/{audience}").raise_for_status()
        account = api.get(f"{path}/service-account-user").raise_for_status().json()["id"]
        management = clients("realm-management")[0]["id"]
        role = api.get(f"clients/{management}/roles/view-users").raise_for_status().json()
        api.post(f"users/{account}/role-mappings/clients/{management}", json=[role]).raise_for_status()
        secret = api.get(f"{path}/client-secret").raise_for_status().json()["value"]
        temporary = Path("/directory/secret.tmp")
        os.umask(0o077)
        temporary.write_text(secret)
        os.chown(temporary, 10001, -1)
        temporary.replace("/directory/secret")


if __name__ == "__main__":
    provision()
