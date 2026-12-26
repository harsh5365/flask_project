import unittest
from unittest.mock import Mock

import httpx

from app.modules.execution.entities import Run
from app.modules.execution.repositories.http_provider import parse, payload
from app.modules.execution.settings import Settings


class ThinkingTests(unittest.TestCase):
    def test_request_flags(self) -> None:
        for enabled in (True, False):
            for provider, model, flag in (
                ("ollama", "qwen3:4b", "think"),
                ("qwen", "qwen-plus", "enable_thinking"),
                ("deepseek", "deepseek-flash", "thinking"),
                ("zai", "glm-4.7", "thinking"),
            ):
                settings = Settings(provider=provider, model=model, thinking=enabled)
                _, _, body = payload(Mock(settings=settings), (), "")
                expected = {"type": "enabled" if enabled else "disabled"}
                self.assertEqual(body[flag], expected if flag == "thinking" else enabled)
        self.assertFalse(Settings().thinking)
        with self.assertRaises(ValueError):
            Settings(provider="openai", model="gpt-4.1", thinking=True)

    def test_ollama_thinking_only(self) -> None:
        run = Mock(spec=Run, settings=Settings(thinking=True))
        response = httpx.Response(200, text=(
            '{"message":{"thinking":"partial"}}\n'
            '{"message":{"content":""},"done":true,"eval_count":8}\n'
        ))
        self.assertEqual("".join(parse(run, response)), "<think>partial</think>")
        self.assertEqual(run.output_tokens, 8)

    def test_reasoning_and_answer_share_event(self) -> None:
        run = Mock(settings=Settings(provider="qwen", model="qwen-plus", thinking=True))
        response = httpx.Response(200, text=(
            'data: {"choices":[{"delta":{"reasoning_content":"first "}}]}\n'
            'data: {"choices":[{"delta":{"reasoning_content":"second","content":"answer"}}]}\n'
            'data: [DONE]\n'
        ))
        self.assertEqual("".join(parse(run, response)), "<think>first second</think>answer")
