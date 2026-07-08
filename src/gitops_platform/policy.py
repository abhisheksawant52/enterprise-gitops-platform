"""Policy gate evaluation.

Evaluates lightweight GitOps guardrails against Argo CD applications before they
are allowed to sync. These checks mirror the intent of the Kyverno/OPA policies
shipped under ``policies/`` and give the control plane a fast, in-process gate.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum

from .argocd_client import Application

logger = logging.getLogger(__name__)

REQUIRED_LABELS = ("team", "app.kubernetes.io/managed-by")


class Severity(str, Enum):
    """Severity of a policy violation."""

    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class Violation:
    """A single policy violation for an application."""

    application: str
    rule: str
    message: str
    severity: Severity


def _check_required_labels(app: Application) -> list[Violation]:
    """Ensure required governance labels are present."""
    missing = [label for label in REQUIRED_LABELS if label not in app.labels]
    if not missing:
        return []
    return [
        Violation(
            application=app.name,
            rule="require-labels",
            message=f"missing required labels: {', '.join(missing)}",
            severity=Severity.ERROR,
        )
    ]


def _check_disallow_latest(app: Application) -> list[Violation]:
    """Reject applications pinned to a mutable ``latest`` revision."""
    if app.revision.strip().lower() in {"latest", "head", ""}:
        return [
            Violation(
                application=app.name,
                rule="disallow-latest-tag",
                message="revision must be an immutable digest or tag, not 'latest'",
                severity=Severity.ERROR,
            )
        ]
    return []


class PolicyEngine:
    """Evaluate policy gates over a set of applications."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._rules = (_check_required_labels, _check_disallow_latest)

    def evaluate(self, apps: list[Application]) -> list[Violation]:
        """Return all violations across ``apps``.

        Args:
            apps: Applications to evaluate.

        Returns:
            A list of :class:`Violation` objects; empty when policy is disabled
            or all applications pass.
        """
        if not self.enabled:
            logger.info("policy engine disabled; skipping evaluation")
            return []

        violations: list[Violation] = []
        for app in apps:
            for rule in self._rules:
                violations.extend(rule(app))
        logger.info("policy evaluation produced %d violations", len(violations))
        return violations

    def gate(self, apps: list[Application]) -> bool:
        """Return ``True`` when no ``ERROR``-severity violations are present."""
        return not any(v.severity is Severity.ERROR for v in self.evaluate(apps))
