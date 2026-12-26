from app.modules.credits.repositories.credit_repository import CreditRepository
from app.modules.credits.schemas import Policy


class CreditService:
    def __init__(
        self,
        repository: CreditRepository,
        models: dict[str, list[str]],
        configured: list[str],
    ):
        self.repository = repository
        self.models = models
        self.configured = configured

    def allocate(self, account: str, verified: bool) -> None:
        if verified:
            self.repository.allocate(account)

    def wallet(self, account: str, offset: int) -> dict:
        return self.repository.wallet(account, offset)

    def policy(self) -> dict:
        return {
            **self.repository.policy(),
            "models": self.models,
            "configured": self.configured,
        }

    def configure(self, policy: Policy) -> None:
        self.repository.configure(policy)
