"""Desired-vs-live state reconciliation.

The reconciler compares the sync/health state reported by Argo CD against the
desired state (everything ``Synced`` and ``Healthy``) and produces a report of
applications that have drifted, gated by the policy engine.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from .argocd_client import Application, ArgoCDClient
from .policy import PolicyEngine, Violation

logger = logging.getLogger(__name__)

DESIRED_SYNC = "Synced"
DESIRED_HEALTH = "Healthy"


@dataclass
class ReconcileReport:
    """Outcome of a single reconciliation pass."""

    total: int = 0
    in_sync: int = 0
    drifted: list[str] = field(default_factory=list)
    violations: list[Violation] = field(default_factory=list)

    @property
    def healthy(self) -> bool:
        """True when nothing has drifted and no error violations exist."""
        return not self.drifted and not self.violations


class Reconciler:
    """Reconcile desired versus live application state.

    Args:
        client: Argo CD client used to fetch live application state.
        policy: Policy engine applied as an admission gate.
    """

    def __init__(self, client: ArgoCDClient, policy: PolicyEngine) -> None:
        self._client = client
        self._policy = policy

    @staticmethod
    def _is_drifted(app: Application) -> bool:
        """Return True when an application is not in its desired state."""
        return app.sync_status != DESIRED_SYNC or app.health_status != DESIRED_HEALTH

    def reconcile(self) -> ReconcileReport:
        """Run one reconciliation pass and return a :class:`ReconcileReport`."""
        apps = self._client.list_applications()
        report = ReconcileReport(total=len(apps))

        for app in apps:
            if self._is_drifted(app):
                report.drifted.append(app.name)
            else:
                report.in_sync += 1

        report.violations = self._policy.evaluate(apps)
        logger.info(
            "reconcile complete total=%d in_sync=%d drifted=%d violations=%d",
            report.total,
            report.in_sync,
            len(report.drifted),
            len(report.violations),
        )
        return report
