"""Unit tests for the reconciler, policy engine, and tenant onboarding."""

from __future__ import annotations

import pytest

from gitops_platform.argocd_client import Application, ArgoCDClient
from gitops_platform.policy import PolicyEngine, Severity
from gitops_platform.reconciler import Reconciler
from gitops_platform.tenant import TenantRegistry, slugify


def test_import_version() -> None:
    import gitops_platform

    assert gitops_platform.__version__ == "0.1.0"


def test_reconcile_detects_drift() -> None:
    reconciler = Reconciler(ArgoCDClient(server="https://argocd.local"), PolicyEngine())
    report = reconciler.reconcile()
    # Fixture data has one OutOfSync app -> at least one drifted entry.
    assert report.total == 2
    assert "web-frontend" in report.drifted


def test_policy_flags_missing_labels() -> None:
    engine = PolicyEngine()
    app = Application(
        name="bad-app",
        namespace="default",
        sync_status="Synced",
        health_status="Healthy",
        revision="latest",
        labels={},
    )
    violations = engine.evaluate([app])
    rules = {v.rule for v in violations}
    assert "require-labels" in rules
    assert "disallow-latest-tag" in rules
    assert all(v.severity is Severity.ERROR for v in violations)


def test_policy_disabled_returns_no_violations() -> None:
    engine = PolicyEngine(enabled=False)
    app = Application("x", "default", "Synced", "Healthy", "latest", {})
    assert engine.evaluate([app]) == []


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Payments Team", "payments-team"), ("Web_Frontend!!", "web-frontend")],
)
def test_slugify(raw: str, expected: str) -> None:
    assert slugify(raw) == expected


def test_tenant_registry_rejects_duplicates() -> None:
    registry = TenantRegistry()
    registry.onboard("Payments", "team@example.com")
    with pytest.raises(ValueError):
        registry.onboard("Payments", "team@example.com")
