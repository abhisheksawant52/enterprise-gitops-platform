"""Multi-tenant onboarding.

Encapsulates the logic for onboarding a new tenant onto the platform: deriving
the tenant namespace, default labels, and the Argo CD ``AppProject`` name that
scopes what the tenant is allowed to deploy.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

_SLUG_RE = re.compile(r"[^a-z0-9-]+")


def slugify(value: str) -> str:
    """Convert an arbitrary string into a DNS-1123-safe slug."""
    slug = _SLUG_RE.sub("-", value.strip().lower()).strip("-")
    if not slug:
        raise ValueError("tenant name produced an empty slug")
    return slug[:63]


@dataclass
class Tenant:
    """A platform tenant and its derived GitOps resources."""

    name: str
    team_email: str
    environments: list[str] = field(default_factory=lambda: ["dev", "prod"])

    @property
    def slug(self) -> str:
        """DNS-safe identifier derived from the tenant name."""
        return slugify(self.name)

    @property
    def project(self) -> str:
        """Argo CD AppProject name that scopes this tenant."""
        return f"tenant-{self.slug}"

    def namespaces(self) -> list[str]:
        """Return the per-environment namespaces owned by the tenant."""
        return [f"{self.slug}-{env}" for env in self.environments]

    def labels(self) -> dict[str, str]:
        """Standard governance labels applied to tenant resources."""
        return {
            "team": self.slug,
            "app.kubernetes.io/managed-by": "gitops-platform",
            "gitops.platform/tenant": self.slug,
        }


class TenantRegistry:
    """In-memory registry of onboarded tenants."""

    def __init__(self) -> None:
        self._tenants: dict[str, Tenant] = {}

    def onboard(self, name: str, team_email: str, environments: list[str] | None = None) -> Tenant:
        """Register a new tenant.

        Args:
            name: Human-readable tenant name.
            team_email: Owning team's contact email.
            environments: Environments to provision; defaults to dev + prod.

        Returns:
            The created :class:`Tenant`.

        Raises:
            ValueError: If a tenant with the same slug already exists.
        """
        tenant = Tenant(name=name, team_email=team_email, environments=environments or ["dev", "prod"])
        if tenant.slug in self._tenants:
            raise ValueError(f"tenant already onboarded: {tenant.slug}")
        self._tenants[tenant.slug] = tenant
        logger.info("onboarded tenant slug=%s project=%s", tenant.slug, tenant.project)
        return tenant

    def get(self, slug: str) -> Tenant | None:
        """Return the tenant for ``slug`` if present."""
        return self._tenants.get(slug)

    def list(self) -> list[Tenant]:
        """Return all onboarded tenants."""
        return list(self._tenants.values())
