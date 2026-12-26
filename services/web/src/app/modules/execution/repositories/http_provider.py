import json
import os
import time
from collections.abc import Generator, Iterator
from dataclasses import asdict

import httpx

from app.modules.execution.entities import Run
from app.modules.execution.errors import ProviderError
from app.modules.prompts import Message

CHAT_ENDPOINTS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "qwen": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions",
    "deepseek": "https://api.deepseek.com/chat/completions",
    "zai": "https://api.z.ai/api/paas/v4/chat/completions",
}


def payload(
    run: Run, messages: tuple[Message, ...], secret: str
) -> tuple[str, dict, dict]:
    config = run.settings
    body = {
        "model": config.model,
        "messages": [asdict(m) for m in messages],
        "stream": True,
    }
    options = {} if config.temperature is None else {"temperature": config.temperature}
    if config.provider == "ollama":
        body.update(think=config.thinking, options=dict(num_predict=config.max_tokens, **options))
        return os.getenv("OLLAMA_URL", "http://ollama:11434") + "/api/chat", {}, body
    body.update(options)
    if config.provider in CHAT_ENDPOINTS:
        limit = "max_completion_tokens" if config.provider == "openai" else "max_tokens"
        body[limit] = config.max_tokens
        if config.provider in {"openai", "qwen", "gemini"}:
            body["stream_options"] = {"include_usage": True}
        if config.provider == "qwen":
            body["enable_thinking"] = config.thinking
        if config.provider in {"deepseek", "zai"}:
            body["thinking"] = {"type": "enabled" if config.thinking else "disabled"}
        return (
            CHAT_ENDPOINTS[config.provider],
            {"Authorization": f"Bearer {secret}"},
            body,
        )
    body["max_tokens"] = config.max_tokens
    if messages[0].role == "system":
        body["system"] = body["messages"].pop(0)["content"]
    headers = {"x-api-key": secret, "anthropic-version": "2023-06-01"}
    return "https://api.anthropic.com/v1/messages", headers, body


def token_count(value: int) -> int:
    if type(value) is not int or not 0 <= value <= 2**31 - 1:
        raise ProviderError("Invalid provider usage.")
    return value


def parse(run: Run, response: httpx.Response) -> Iterator[str]:
    # Frame provider-reported thinking in the same stream used for live and saved output.
    in_thinking = False

    def fragments(thinking: str | None, content: str | None) -> Iterator[str]:
        nonlocal in_thinking
        if thinking:
            if not in_thinking:
                yield "<think>"
                in_thinking = True
            yield thinking
        if content:
            if in_thinking:
                yield "</think>"
                in_thinking = False
            yield content
        elif not thinking:
            yield ""

    provider = run.settings.provider
    for line in response.iter_lines():
        if not line:
            continue
        if provider != "ollama":
            if not line.startswith("data:"):
                continue
            line = line[5:].strip()
            if line == "[DONE]" and provider in CHAT_ENDPOINTS:
                break
        event = json.loads(line)
        if "error" in event:
            raise ProviderError("Provider stopped generation.")
        if provider == "ollama":
            if event.get("done"):
                run.input_tokens = event.get("prompt_eval_count")
                run.output_tokens = event.get("eval_count")
            message = event["message"]
            yield from fragments(message.get("thinking"), message.get("content"))
            if event.get("done"):
                break
        elif provider in CHAT_ENDPOINTS:
            if usage := event.get("usage"):
                run.input_tokens = token_count(usage["prompt_tokens"])
                run.output_tokens = token_count(usage["completion_tokens"])
            for choice in event["choices"]:
                if choice.get("finish_reason") == "error":
                    raise ProviderError("Provider stopped generation.")
                delta = choice.get("delta") or {}
                yield from fragments(delta.get("reasoning_content"), delta.get("content"))
            if usage:
                yield ""
        else:
            kind = event["type"]
            if kind == "message_start":
                usage = event["message"]["usage"]
                run.input_tokens = token_count(usage["input_tokens"])
                if "output_tokens" in usage:
                    run.output_tokens = token_count(usage["output_tokens"])
                yield ""
            elif kind == "content_block_delta":
                yield event["delta"].get("text", "")
            elif kind == "message_delta":
                run.output_tokens = token_count(event["usage"]["output_tokens"])
                yield ""
            elif kind == "message_stop":
                return
    else:
        raise ProviderError("Stream interrupted. Submission was not retried.")
    if in_thinking:
        yield "</think>"


class HTTPProvider:
    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.transport = transport

    def stream(
        self, run: Run, messages: tuple[Message, ...], secret: str
    ) -> Generator[str]:
        url, headers, body = payload(run, messages, secret)
        with httpx.Client(
            transport=self.transport, timeout=httpx.Timeout(120, connect=10)
        ) as client:
            for attempt in range(3):
                delay = 2**attempt
                try:
                    with client.stream(
                        "POST", url, headers=headers, json=body
                    ) as response:
                        if response.status_code in (401, 403):
                            raise ProviderError("Provider rejected the credentials.")
                        if response.status_code == 429:
                            retry = response.headers.get("Retry-After", "")
                            if retry.isdecimal():
                                delay = max(delay, int(retry))
                            if delay > 30 or attempt == 2:
                                raise ProviderError("Provider rate limit reached.")
                        elif not response.is_success:
                            raise ProviderError(
                                f"Provider returned HTTP {response.status_code}."
                            )
                        else:
                            yield from parse(run, response)
                            return
                except httpx.ConnectError, httpx.ConnectTimeout:
                    if attempt == 2:
                        raise ProviderError("Cannot connect to provider.") from None
                except httpx.HTTPError, KeyError, TypeError, ValueError, AttributeError:
                    raise ProviderError(
                        "Incomplete response. Submission was not retried."
                    ) from None
                # Check the claim before another request, including during backoff.
                for _ in range(delay):
                    time.sleep(1)
                    yield ""
