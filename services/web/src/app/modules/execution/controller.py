import time
from collections.abc import Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import TypeAdapter

from app.modules.access import current_account, require_user
from app.modules.access.entities import Account
from app.modules.execution.entities import Run
from app.modules.execution.schemas import Submission
from app.modules.execution.services.run_service import RunService
from app.modules.execution.settings import Settings

router = APIRouter(prefix="/runs", tags=["execution"])
User = Annotated[Account, Depends(require_user)]
Runner = Annotated[Account, Depends(current_account)]


def service(request: Request) -> RunService:
    return request.app.state.execution


Execution = Annotated[RunService, Depends(service)]


@router.get("/settings")
def preferences(user: Runner, runs: Execution, prompt: UUID | None = None) -> dict:
    settings = runs.preferences(user.subject, prompt)
    if settings is None:
        raise HTTPException(404, "Prompt unavailable")
    return {
        **runs.funding(user.subject),
        "settings": settings,
        **runs.model_options(),
        "keys": runs.keys(user.subject),
        "key_storage": runs.cipher is not None,
    }


@router.put("/settings", status_code=204)
def save_preferences(
    prompt: UUID, settings: Settings, user: User, runs: Execution
) -> None:
    try:
        saved = runs.save_preferences(user.subject, prompt, settings)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not saved:
        raise HTTPException(404, "Prompt unavailable")


@router.put("/keys/{provider}", status_code=204)
def save_key(
    provider: str, user: User, runs: Execution, x_provider_key: Annotated[str, Header()]
) -> None:
    try:
        runs.change_key(user.subject, provider, x_provider_key)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.delete("/keys/{provider}", status_code=204)
def remove_key(provider: str, user: User, runs: Execution) -> None:
    try:
        runs.change_key(user.subject, provider, None)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/estimate")
def estimate(body: Submission, user: Runner, runs: Execution) -> dict:
    try:
        result = runs.estimate(user.subject, body)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if result is None:
        raise HTTPException(404, "Prompt unavailable")
    return result


@router.post("", status_code=202)
def submit(
    body: Submission,
    user: Runner,
    runs: Execution,
    x_provider_key: Annotated[str | None, Header()] = None,
) -> dict[str, UUID]:
    try:
        if x_provider_key is not None:
            raise HTTPException(422, "Manage provider keys in Run settings")
        key = runs.submit(user.subject, body)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not key:
        raise HTTPException(404, "Prompt unavailable")
    return {"id": key}


@router.get("")
def history(
    user: User,
    runs: Execution,
    prompt: UUID | None = None,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
) -> list[Run]:
    return runs.history(user.subject, prompt, offset)


@router.get("/{key}")
def get(key: UUID, user: User, runs: Execution) -> Run:
    run = runs.get(user.subject, key)
    if not run:
        raise HTTPException(404, "Run unavailable")
    return run


@router.post("/{key}/cancel", status_code=204)
def cancel(key: UUID, user: User, runs: Execution) -> None:
    if not runs.cancel(user.subject, key):
        raise HTTPException(404, "Active run unavailable")


@router.delete("/{key}", status_code=204)
def delete(key: UUID, user: User, runs: Execution) -> None:
    if not runs.delete(user.subject, key):
        raise HTTPException(404, "Finished run unavailable")


@router.get("/{key}/stream")
def stream(key: UUID, user: User, runs: Execution) -> StreamingResponse:
    serializer = TypeAdapter(Run)
    first = get(key, user, runs)

    def updates() -> Iterator[str]:
        current = first
        previous = None
        while current:
            if current != previous:
                yield f"data: {serializer.dump_json(current).decode()}\n\n"
            else:
                yield ": waiting\n\n"
            if current.finished_at:
                return
            previous = current
            time.sleep(0.5)
            current = runs.get(user.subject, key)

    return StreamingResponse(
        updates(),
        media_type="text/event-stream",
        headers={"Cache-Control": "private, no-store"},
    )
