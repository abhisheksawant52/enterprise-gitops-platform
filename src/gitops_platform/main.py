"""FastAPI application exposing the GitOps platform control-plane API.

Endpoints:
    * ``GET /health``  – liveness probe.
    * ``GET /ready``   – readiness probe.
    * ``GET /api/v1/applications`` – list Argo CD applications.
    * ``POST /api/v1/reconcile``   – run a reconciliation pass.
    * ``GET /api/v1/policy/violations`` – current policy violations.
    * ``POST /api/v1/tenants``     – onboard a tenant.
    * ``GET /api/v1/tenants``      – list tenants.
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, EmailStr, Field

from . import __version__
from .argocd_client import ArgoCDClient
from .config import Settings, get_settings
from .logging_config import configure_logging
from .policy import PolicyEngine
from .reconciler import Reconciler
from .tenant import TenantRegistry


class HealthResponse(BaseModel):
    """Health/readiness payload."""

    status: str
    service: str
    version: str


class TenantRequest(BaseModel):
    """Request body for onboarding a tenant."""

    name: str = Field(..., min_length=1, examples=["Payments Team"])
    team_email: EmailStr
    environments: list[str] = Field(default_factory=lambda: ["dev", "prod"])


def create_app(settings: Settings | None = None) -> FastAPI:
    """Application factory.

    Args:
        settings: Optional settings override (useful for tests).

    Returns:
        A configured :class:`fastapi.FastAPI` instance.
    """
    settings = settings or get_settings()
    configure_logging(level=settings.log_level, json_output=settings.log_json)

    app = FastAPI(
        title="Enterprise GitOps Platform",
        version=__version__,
        description="Control plane for reconciling, gating, and onboarding GitOps workloads.",
    )

    client = ArgoCDClient(
        server=settings.argocd_server,
        token=settings.argocd_token,
        verify_tls=settings.argocd_verify_tls,
    )
    policy = PolicyEngine(enabled=settings.policy_enabled)
    reconciler = Reconciler(client=client, policy=policy)
    registry = TenantRegistry()

    @app.get("/health", response_model=HealthResponse, tags=["ops"])
    def health() -> HealthResponse:
        """Liveness probe."""
        return HealthResponse(status="ok", service=settings.app_name, version=__version__)

    @app.get("/ready", response_model=HealthResponse, tags=["ops"])
    def ready() -> HealthResponse:
        """Readiness probe."""
        return HealthResponse(status="ready", service=settings.app_name, version=__version__)

    @app.get("/api/v1/applications", tags=["applications"])
    def list_applications() -> dict[str, object]:
        """List Argo CD applications tracked by the platform."""
        apps = client.list_applications()
        return {"count": len(apps), "items": [vars(a) for a in apps]}

    @app.post("/api/v1/reconcile", tags=["reconcile"])
    def reconcile() -> dict[str, object]:
        """Run a reconciliation pass and return the report."""
        report = reconciler.reconcile()
        return {
            "total": report.total,
            "in_sync": report.in_sync,
            "drifted": report.drifted,
            "healthy": report.healthy,
            "violations": [vars(v) | {"severity": v.severity.value} for v in report.violations],
        }

    @app.get("/api/v1/policy/violations", tags=["policy"])
    def policy_violations() -> dict[str, object]:
        """Return current policy violations across all applications."""
        violations = policy.evaluate(client.list_applications())
        return {
            "count": len(violations),
            "items": [vars(v) | {"severity": v.severity.value} for v in violations],
        }

    @app.post("/api/v1/tenants", status_code=status.HTTP_201_CREATED, tags=["tenants"])
    def onboard_tenant(body: TenantRequest) -> dict[str, object]:
        """Onboard a new tenant onto the platform."""
        try:
            tenant = registry.onboard(body.name, str(body.team_email), body.environments)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
        return {
            "slug": tenant.slug,
            "project": tenant.project,
            "namespaces": tenant.namespaces(),
            "labels": tenant.labels(),
        }

    @app.get("/api/v1/tenants", tags=["tenants"])
    def list_tenants() -> dict[str, object]:
        """List onboarded tenants."""
        tenants = registry.list()
        return {
            "count": len(tenants),
            "items": [{"slug": t.slug, "project": t.project} for t in tenants],
        }

    return app


app = create_app()


def main() -> None:
    """Run the service with uvicorn (console-script entrypoint)."""
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "gitops_platform.main:app",
        host=settings.host,
        port=settings.port,
        log_config=None,
    )


if __name__ == "__main__":
    main()
