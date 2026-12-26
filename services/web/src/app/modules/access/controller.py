import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.modules.access.entities import Account

router = APIRouter(tags=["access"])


def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False)),
) -> Account:
    try:
        if credentials is None:
            raise jwt.InvalidTokenError
        account = request.app.state.keycloak.authenticate(credentials.credentials)
        if metrics := getattr(request.app.state, "metrics", None):
            metrics.record_user(account.subject)
        return account
    except jwt.PyJWKClientConnectionError as error:
        raise HTTPException(503, "Identity provider unavailable") from error
    except jwt.PyJWTError as error:
        raise HTTPException(401, "Invalid or missing token", headers={"WWW-Authenticate": "Bearer"}) from error
    except PermissionError as error:
        raise HTTPException(403, "Application role required") from error


def require_admin(account: Account = Depends(require_user)) -> Account:
    if not account.admin:
        raise HTTPException(403, "Administrator role required")
    return account


@router.get("/me")
def current_account(request: Request, account: Account = Depends(require_user)) -> Account:
    request.app.state.credits.allocate(account.subject, account.verified)
    return account
