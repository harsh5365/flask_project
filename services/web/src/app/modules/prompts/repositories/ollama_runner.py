import os
from dataclasses import asdict

import httpx

from app.modules.prompts.message import Message
from app.modules.prompts.run_unavailable import RunUnavailable


class OllamaRunner:
    def run(self, messages: tuple[Message, ...]) -> str:
        url = os.getenv("OLLAMA_URL", "http://ollama:11434")
        try:
            result = httpx.post(
                url + "/api/chat",
                timeout=120,
                json={
                    "model": "qwen3:4b",
                    "messages": [asdict(message) for message in messages],
                    "stream": False,
                    "think": False,
                    "options": {"num_predict": 512},
                },
            )
            return result.raise_for_status().json()["message"]["content"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise RunUnavailable from error
