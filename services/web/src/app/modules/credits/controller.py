from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.modules.access import current_account, require_admin
from app.modules.access.entities import Account
from app.modules.credits.schemas import Policy
from app.modules.credits.services.credit_service import CreditService

router = APIRouter(tags=["credits"])


def service(request: Request) -> CreditService:
    return request.app.state.credits


Credits = Annotated[CreditService, Depends(service)]


@router.get("/credits")
def wallet(
    user: Annotated[Account, Depends(current_account)],
    credits: Credits,
    offset: Annotated[int, Query(ge=0, le=2**31 - 1)] = 0,
) -> dict:
    return credits.wallet(user.subject, offset)


@router.get("/admin/credits", dependencies=[Depends(require_admin)])
def policy(credits: Credits) -> dict:
    return credits.policy()


@router.put("/admin/credits", status_code=204, dependencies=[Depends(require_admin)])
def configure(policy: Policy, credits: Credits) -> None:
    credits.configure(policy)
