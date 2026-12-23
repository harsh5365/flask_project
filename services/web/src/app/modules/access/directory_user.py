from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DirectoryUser:
    id: str
    username: str
    email: str | None
    enabled: bool
