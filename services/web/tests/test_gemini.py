import unittest
from datetime import UTC, datetime

from app.modules.execution.settings import Settings


class GeminiSettingsTests(unittest.TestCase):
    def test_flash_rate_is_based_on_dispatch_date(self) -> None:
        settings = Settings(provider="gemini", model="gemini-3.8-flash")
        before = datetime(2026, 12, 31, 23, 59, tzinfo=UTC)
        after = datetime(2027, 1, 1, tzinfo=UTC)
        self.assertEqual(settings.cost(1000, 1000, before), 0.0045)
        self.assertEqual(settings.cost(1000, 1000, after), 0.009)
        self.assertIsNone(settings.cost(1000, None, after))

    def test_flash_lite_and_provider_validation(self) -> None:
        settings = Settings(provider="gemini", model="gemini-3.5-flash-lite")
        self.assertEqual(settings.cost(1000, 1000), 0.0028)
        with self.assertRaises(ValueError):
            Settings(provider="gemini", model="gpt-4.1")
