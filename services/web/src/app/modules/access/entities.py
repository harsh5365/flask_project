from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Account:
    issuer: str
    subject: str
    admin: bool
    handle: str | None = None
    verified: bool = False
