from decimal import Decimal
from typing import Protocol
from uuid import UUID

from app.modules.access.activity import Activity


class AdminRepository(Protocol):
    def logs(self, limit: int) -> list[Activity]: ...

    def analytics(self) -> dict[str, int]: ...

    def models(self) -> dict[str, bool]: ...

    def set_model(self, model: str, enabled: bool) -> None: ...

    def grant(
        self, key: UUID, admin: str, account: str, amount: int
    ) -> Decimal | None: ...
