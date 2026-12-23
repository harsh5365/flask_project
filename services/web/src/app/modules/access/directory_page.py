from dataclasses import dataclass

from app.modules.access.directory_user import DirectoryUser


@dataclass(frozen=True, slots=True)
class DirectoryPage:
    total: int
    users: list[DirectoryUser]
