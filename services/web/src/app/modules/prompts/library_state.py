from dataclasses import dataclass


@dataclass(frozen=True)
class LibraryState:
    owned: bool
    saved_in: tuple[str, ...]
    stars: int
    starred: bool
    reported_versions: tuple[int, ...]
