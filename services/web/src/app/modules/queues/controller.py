from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request

from app.modules.access import require_admin
from app.modules.queues.errors import MonitorUnavailable
from app.modules.queues.services.queue_service import QueueService
from app.modules.queues.snapshot import Snapshot

router = APIRouter(
    prefix="/admin/queues", tags=["administration"], dependencies=[Depends(require_admin)]
)


def service(request: Request) -> QueueService:
    return request.app.state.queues


Monitor = Annotated[QueueService, Depends(service)]


@router.get("")
def status(monitor: Monitor) -> Snapshot:
    try:
        return monitor.snapshot()
    except MonitorUnavailable as error:
        raise HTTPException(503, "Queue monitor unavailable") from error


@router.post("/{key}/retry", status_code=202)
def retry(key: UUID, monitor: Monitor) -> None:
    try:
        if not monitor.retry(key):
            raise HTTPException(409, "Failure no longer eligible for retry")
    except MonitorUnavailable as error:
        raise HTTPException(503, "Queue monitor unavailable") from error


@router.post("/{queue}/consumption/{action}", status_code=202)
def consumption(
    queue: Literal["execution", "maintenance", "analytics", "indexing", "email"],
    action: Literal["pause", "resume"],
    monitor: Monitor,
) -> None:
    try:
        if not monitor.set_paused(queue, action == "pause"):
            raise HTTPException(409, "Queue worker unavailable or ambiguous")
    except MonitorUnavailable as error:
        raise HTTPException(503, "Queue command unconfirmed") from error
