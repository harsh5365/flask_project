from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.modules.access import require_admin
from app.modules.access.entities import Account
from app.modules.access.services.admin_service import AdminService

router = APIRouter(
    prefix="/admin", tags=["administration"], dependencies=[Depends(require_admin)]
)


def service(request: Request) -> AdminService:
    return request.app.state.admin


Admin = Annotated[AdminService, Depends(service)]


@router.get("/analytics")
def analytics(admin: Admin) -> dict[str, int]:
    return admin.analytics()


@router.get("/models")
def models(admin: Admin) -> dict[str, bool]:
    return admin.models()


@router.put("/models/{model}", status_code=204)
def set_model(model: str, enabled: bool, admin: Admin) -> None:
    admin.set_model(model, enabled)


@router.put("/grants/{key}")
def grant(
    key: UUID,
    account: Annotated[str, Query(min_length=1, max_length=255, pattern=r"\S")],
    amount: Annotated[int, Query(gt=0, le=2**63 - 1)],
    actor: Annotated[Account, Depends(require_admin)],
    admin: Admin,
) -> Decimal:
    balance = admin.grant(key, actor.subject, account, amount)
    if balance is None:
        raise HTTPException(409, "Grant ID already used")
    return balance
