"""Common interface every submit engine follows.

To add a new engine: subclass SubmitEngine, set `name`, `label`, `permission`,
`cost_setting`, implement `submit` and `can_submit`, then register it in engines/registry.py.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.core.config import settings
from app.modules.sites.models import Site


@dataclass
class SubmitResult:
    url: str
    ok: bool
    error: str | None = None


class SubmitEngine(ABC):
    name: str
    label: str
    permission: str  # user permission needed to use this engine
    cost_setting: str  # name of the Settings field with credits per URL

    @property
    def cost_per_url(self) -> int:
        return getattr(settings, self.cost_setting)

    @abstractmethod
    def can_submit(self, site: Site, url: str) -> str | None:
        """None if this URL may be sent for this site, else the reason it can't."""

    @abstractmethod
    def submit(self, site: Site, urls: list[str]) -> list[SubmitResult]:
        """Submit URLs (all belonging to `site`). Must return one result per URL."""

    @staticmethod
    def fail_all(urls: list[str], error: str) -> list[SubmitResult]:
        return [SubmitResult(url=u, ok=False, error=error) for u in urls]
