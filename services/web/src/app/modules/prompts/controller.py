from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.modules.access import require_user
from app.modules.access.entities import Account
from app.modules.prompts.discovery import Ranking
from app.modules.prompts.discovery_results import DiscoveryResults
from app.modules.prompts.entities import Prompt
from app.modules.prompts.errors import SearchUnavailable
from app.modules.prompts.schemas import Draft
from app.modules.prompts.services.prompt_service import PromptService

router = APIRouter(prefix="/prompts", tags=["prompts"])


def service(request: Request) -> PromptService:
    return request.app.state.prompts


def found(result: Prompt | None) -> Prompt:
    if result is None:
        raise HTTPException(404, "Prompt not found")
    return result


@router.post("", status_code=201)
def create(
    draft: Draft,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> Prompt:
    prompts.identify(user.subject, user.handle)
    return found(
        prompts.save(
            user.subject,
            None,
            draft.title,
            draft.messages,
            draft.public,
            draft.tags,
            draft.note,
        )
    )


@router.put("/{key}")
def revise(
    key: UUID,
    draft: Draft,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> Prompt:
    prompts.identify(user.subject, user.handle)
    return found(
        prompts.save(
            user.subject,
            key,
            draft.title,
            draft.messages,
            draft.public,
            draft.tags,
            draft.note,
        )
    )


@router.get("/mine")
def mine(
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> list[Prompt]:
    prompts.identify(user.subject, user.handle)
    return prompts.owned(user.subject)


@router.get("/{key}/versions")
def versions(
    key: UUID,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> list[Prompt]:
    history = prompts.history(user.subject, key)
    if not history:
        raise HTTPException(404, "Prompt not found")
    return history


@router.post("/{key}/versions/{version}/restore", status_code=201)
def restore(
    key: UUID,
    version: int,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> Prompt:
    return found(prompts.restore(user.subject, key, version))


@router.get("/discover")
def discover(
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
    q: Annotated[str, Query(max_length=500)] = "",
    suggest: bool = False,
    rank: Ranking = "recent",
    category: Annotated[str, Query(max_length=100)] = "",
    creator: Annotated[str, Query(max_length=255)] = "",
) -> DiscoveryResults:
    return prompts.discover(user.subject, q, rank, category, creator, suggest)


@router.get("/{key}")
def read(
    key: UUID,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> Prompt:
    return found(prompts.get(user.subject, key))


@router.get("")
def search(
    q: Annotated[str, Query(min_length=1, max_length=500)],
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> list[Prompt]:
    try:
        return prompts.search(user.subject, q)
    except SearchUnavailable as error:
        raise HTTPException(503, "Search temporarily unavailable") from error
