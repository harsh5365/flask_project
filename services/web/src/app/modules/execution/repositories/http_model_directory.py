import os
import re
from functools import cached_property

import httpx

from app.modules.execution.repositories.http_provider import CHAT_ENDPOINTS
from app.modules.execution.settings import PREFIXES

NON_CHAT = re.compile(
    r"embed|rerank|moderation|image|audio|tts|transcri|realtime|codex|deep-research|computer-use|robotics|live-|qwen-mt-|video|search-preview|instruct|gpt-5[.0-9]*-pro"
)


def compatible(provider: str, name: str) -> bool:
    if not re.fullmatch(r"[a-zA-Z0-9_~.][a-zA-Z0-9_~.:/+@-]{0,199}", name):
        return False
    if provider in PREFIXES:
        return name.startswith(PREFIXES[provider]) and not NON_CHAT.search(name)
    return True


class HTTPModelDirectory:
    def __init__(self, client: httpx.Client):
        self.client = client

    def _get(self, url: str, **kwargs) -> dict:
        return self.client.get(url, **kwargs).raise_for_status().json()

    @cached_property
    def directory(self) -> dict:
        try:
            return self._get("https://models.dev/api.json")
        except httpx.HTTPError, ValueError:
            # Share a single failed lookup across providers for this refresh.
            return {}

    def listing(self, provider: str) -> tuple[list[str], str]:
        key = os.getenv(f"CATALOG_{provider.upper()}_API_KEY")
        if provider == "ollama":
            base = os.getenv("OLLAMA_URL", "http://ollama:11434")
            rows = self._get(base + "/api/tags")["models"]
            names = [
                r["name"]
                for r in rows
                if not re.search("embed|rerank|:cloud|-cloud", r["name"], re.I)
            ]
            source = "Installed"
        elif provider == "openrouter":
            rows = self._get("https://openrouter.ai/api/v1/models")["data"]
            names = [
                r["id"]
                for r in sorted(rows, key=lambda r: r["created"], reverse=True)
                if "text" in r["architecture"]["input_modalities"]
                and r["architecture"]["output_modalities"] == ["text"]
            ]
            source = "Provider API"
        elif key:
            names = self._vendor(provider, key)
            source = "Provider API"
        else:
            slug = {"gemini": "google", "qwen": "alibaba"}.get(provider, provider)
            rows = self.directory[slug]["models"].values()
            names = [
                r["id"]
                for r in sorted(
                    rows, key=lambda r: r.get("release_date", ""), reverse=True
                )
                if r.get("status") != "deprecated"
                and "text" in r["modalities"]["input"]
                and r["modalities"]["output"] == ["text"]
            ]
            source = "Models.dev"
        return list(dict.fromkeys(n for n in names if compatible(provider, n))), source

    def _vendor(self, provider: str, key: str) -> list[str]:
        if provider == "anthropic":
            url = "https://api.anthropic.com/v1/models"
            headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
        elif provider == "gemini":
            url = "https://generativelanguage.googleapis.com/v1beta/models"
            headers = {"x-goog-api-key": key}
        else:
            url = CHAT_ENDPOINTS[provider].removesuffix("/chat/completions") + "/models"
            rows = self._get(url, headers={"Authorization": f"Bearer {key}"})["data"]
            return [
                r["id"]
                for r in sorted(rows, key=lambda r: r.get("created") or 0, reverse=True)
            ]

        names = []
        params = {}
        for _ in range(50):
            page = self._get(url, headers=headers, params=params)
            if provider == "gemini":
                names.extend(
                    r["name"].removeprefix("models/")
                    for r in page["models"]
                    if "generateContent" in r["supportedGenerationMethods"]
                )
                if not page.get("nextPageToken"):
                    return names
                params = {"pageToken": page["nextPageToken"]}
            else:
                names.extend(r["id"] for r in page["data"])
                if not page.get("has_more"):
                    return names
                params = {"after_id": page["last_id"]}
        raise ValueError("Too many pages")
