from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.modules.access import require_admin, require_user
from app.modules.access.entities import Account
from app.modules.prompts.controller import found
from app.modules.prompts.entities import Prompt
from app.modules.prompts.library_state import LibraryState
from app.modules.prompts.report_request import ReportRequest
from app.modules.prompts.run_unavailable import RunUnavailable
from app.modules.prompts.services.library_service import LibraryService

router = APIRouter(tags=["library"], dependencies=[Depends(require_user)])


def library(request: Request) -> LibraryService:
    return request.app.state.library


Library = Annotated[LibraryService, Depends(library)]
User = Annotated[Account, Depends(require_user)]
Collection = Annotated[str, Query(min_length=1, max_length=100, pattern=r"\S")]


@router.get("/prompts/explore")
def explore(
    user: User,
    service: Library,
    featured: bool = False,
    include_mine: bool = False,
    q: Annotated[str, Query(max_length=500)] = "",
) -> list[Prompt]:
    actor = user.subject if include_mine and not featured else None
    return service.explore(featured, q, actor)


@router.get("/prompts/saved")
def saved(
    user: User, service: Library, collection: Collection = "bookmarks"
) -> list[Prompt]:
    return service.saved(user.subject, collection)


@router.put("/prompts/{key}/saved", status_code=204)
def remember(
    key: UUID, user: User, service: Library, collection: Collection = "bookmarks"
) -> None:
    if not service.remember(user.subject, key, collection):
        raise HTTPException(404, "Prompt not found")


@router.delete("/prompts/{key}/saved", status_code=204)
def forget(
    key: UUID, user: User, service: Library, collection: Collection = "bookmarks"
) -> None:
    service.forget(user.subject, key, collection)


@router.post("/prompts/{key}/versions/{version}/fork", status_code=201)
def fork(key: UUID, version: int, user: User, service: Library) -> Prompt:
    return found(service.fork(user.subject, key, version))


@router.post("/prompts/{key}/versions/{version}/run")
def run(
    key: UUID,
    version: int,
    values: dict[str, str],
    user: User,
    service: Library,
) -> dict[str, str]:
    try:
        output = service.run(user.subject, key, version, values)
    except ValueError as error:
        raise HTTPException(
            422, "Check template variables and message length"
        ) from error
    except RunUnavailable as error:
        raise HTTPException(503, "Local model unavailable") from error
    if output is None:
        raise HTTPException(404, "Prompt not found")
    return {"output": output}


@router.put(
    "/admin/featured/{key}", status_code=204, dependencies=[Depends(require_admin)]
)
def feature(key: UUID, enabled: bool, service: Library) -> None:
    if not service.feature(key, enabled):
        raise HTTPException(404, "Prompt not found")


@router.get("/prompts/collections")
def collections(user: User, service: Library) -> list[str]:
    return service.collections(user.subject)


@router.get("/prompts/{key}/library")
def state(key: UUID, user: User, service: Library) -> LibraryState:
    result = service.state(user.subject, key)
    if result is None:
        raise HTTPException(404, "Prompt not found")
    return result


@router.put("/prompts/{key}/star", status_code=204)
def star(key: UUID, user: User, service: Library) -> None:
    if not service.star(user.subject, key, True):
        raise HTTPException(404, "Prompt not found")


@router.delete("/prompts/{key}/star", status_code=204)
def unstar(key: UUID, user: User, service: Library) -> None:
    if not service.star(user.subject, key, False):
        raise HTTPException(404, "Prompt not found")


@router.post("/prompts/{key}/versions/{version}/report", status_code=204)
def report(
    key: UUID, version: int, body: ReportRequest, user: User, service: Library
) -> None:
    if not service.report(user.subject, key, version, body.reason):
        raise HTTPException(404, "Prompt not found")
