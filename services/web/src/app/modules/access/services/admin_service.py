from decimal import Decimal
from uuid import UUID

from app.modules.access.repositories.admin_repository import AdminRepository


class AdminService:
    def __init__(self, repository: AdminRepository):
        self.repository = repository

    def analytics(self) -> dict[str, int]:
        return self.repository.analytics()

    def models(self) -> dict[str, bool]:
        return self.repository.models()

    def set_model(self, model: str, enabled: bool) -> None:
        self.repository.set_model(model, enabled)

    def grant(self, key: UUID, admin: str, account: str, amount: int) -> Decimal | None:
        return self.repository.grant(key, admin, account, amount)
