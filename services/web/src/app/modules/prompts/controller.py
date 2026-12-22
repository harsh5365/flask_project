from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.modules.access import require_user
from app.modules.access.entities import Account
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
    return found(prompts.save(user.subject, None, **draft.model_dump()))


@router.put("/{key}")
def revise(
    key: UUID,
    draft: Draft,
    user: Annotated[Account, Depends(require_user)],
    prompts: Annotated[PromptService, Depends(service)],
) -> Prompt:
    return found(prompts.save(user.subject, key, **draft.model_dump()))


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
