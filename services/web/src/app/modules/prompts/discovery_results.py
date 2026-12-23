from dataclasses import dataclass

from app.modules.prompts.discovery_item import DiscoveryItem


@dataclass(frozen=True)
class DiscoveryResults:
    items: list[DiscoveryItem]
    creators: list[str]
    collections: list[str]
    categories: tuple[str, ...]
    degraded: bool
