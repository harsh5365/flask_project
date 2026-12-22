"""FastAPI application factory and dependency wiring."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import create_database
from app.modules.access.controller import router as access_router
from app.modules.access.keycloak import Keycloak
from app.modules.prompts.controller import router as prompts_router
from app.modules.prompts.repositories.elastic_index import ElasticIndex
from app.modules.prompts.repositories.sql_prompt_repository import SQLPromptRepository
from app.modules.prompts.services.prompt_service import PromptService


def create_app(test_config: dict | None = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    config = test_config or {}
    engine = create_database(config.get("DATABASE_URL"))

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Prompt Manager", lifespan=lifespan)
    app.state.prompts = PromptService(SQLPromptRepository(engine), ElasticIndex())
    app.include_router(prompts_router)
    app.state.keycloak = Keycloak()
    app.include_router(access_router)
    return app
