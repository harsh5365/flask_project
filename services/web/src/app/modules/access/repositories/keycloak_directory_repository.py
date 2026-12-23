import os
from pathlib import Path

import httpx

from app.modules.access.directory_page import DirectoryPage
from app.modules.access.directory_user import DirectoryUser
from app.modules.access.errors import DirectoryUnavailable


class KeycloakDirectoryRepository:
    def __init__(self) -> None:
        public = os.getenv("KEYCLOAK_URL", "http://127.0.0.1:8080")
        self.host = os.getenv("KEYCLOAK_INTERNAL_URL", public)

    def users(self, offset: int, limit: int) -> DirectoryPage:
        try:
            secret = Path(os.environ["DIRECTORY_SECRET_FILE"]).read_text().strip()
            with httpx.Client(base_url=self.host, timeout=2) as api:
                token = api.post("/realms/prompt-manager/protocol/openid-connect/token", data={
                    "client_id": "prompt-directory",
                    "client_secret": secret,
                    "grant_type": "client_credentials",
                }).raise_for_status().json()["access_token"]
                api.headers["Authorization"] = f"Bearer {token}"
                path = "/admin/realms/prompt-manager/users"
                total = api.get(f"{path}/count").raise_for_status().json()
                if not limit:
                    return DirectoryPage(total, [])
                rows = api.get(path, params={
                    "first": offset, "max": limit, "briefRepresentation": True,
                }).raise_for_status().json()
                return DirectoryPage(total, [
                    DirectoryUser(row["id"], row["username"], row.get("email"), row["enabled"])
                    for row in rows
                ])
        except (httpx.HTTPError, OSError, KeyError, ValueError) as error:
            raise DirectoryUnavailable from error
