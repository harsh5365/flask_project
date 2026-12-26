import logging

import httpx

from app.modules.execution.repositories.model_directory import ModelDirectory
from app.modules.execution.repositories.run_repository import RunRepository
from app.modules.execution.settings import MODELS


def refresh_models(runs: RunRepository, directory: ModelDirectory) -> None:
    for provider in MODELS:
        try:
            names, source = directory.listing(provider)
            if not names:
                raise ValueError("Empty listing")
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
        ) as exc:
            logging.warning(
                "Keeping previous %s models (%s)", provider, type(exc).__name__
            )
            continue
        runs.replace_catalog(provider, names, source)
