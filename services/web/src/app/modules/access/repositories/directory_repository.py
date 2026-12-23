from typing import Protocol

from app.modules.access.directory_page import DirectoryPage


class DirectoryRepository(Protocol):
    def users(self, offset: int, limit: int) -> DirectoryPage: ...
