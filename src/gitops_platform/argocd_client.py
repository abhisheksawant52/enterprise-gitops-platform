"""A thin, dependency-light Argo CD API client.

The client models the subset of the Argo CD REST API the control plane needs:
listing applications and reading their sync/health status. Network calls are
intentionally stubbed with in-memory fixtures so the package imports and runs
without a live cluster; swap :meth:`_request` for a real HTTP call in
production.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Application:
    """Represents an Argo CD Application resource (subset of fields)."""

    name: str
    namespace: str
    sync_status: str
    health_status: str
    revision: str
    labels: dict[str, str] = field(default_factory=dict)


class ArgoCDClient:
    """Minimal Argo CD API client.

    Args:
        server: Base URL of the Argo CD API server.
        token: Bearer token used for authentication.
        verify_tls: Whether to verify the server's TLS certificate.
    """

    def __init__(self, server: str, token: str = "", verify_tls: bool = True) -> None:
        self.server = server.rstrip("/")
        self._token = token
        self.verify_tls = verify_tls

    def _headers(self) -> dict[str, str]:
        """Build request headers, including auth when a token is present."""
        headers = {"Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _request(self, path: str) -> list[dict[str, object]]:
        """Perform an API request.

        This reference implementation returns deterministic fixtures instead of
        making network calls, so the control plane is testable offline.
        """
        logger.debug("argocd request path=%s server=%s", path, self.server)
        return [
            {
                "name": "payments-api",
                "namespace": "payments",
                "sync": "Synced",
                "health": "Healthy",
                "revision": "a1b2c3d",
                "labels": {"team": "payments", "app.kubernetes.io/managed-by": "argocd"},
            },
            {
                "name": "web-frontend",
                "namespace": "web",
                "sync": "OutOfSync",
                "health": "Progressing",
                "revision": "e4f5g6h",
                "labels": {"team": "web", "app.kubernetes.io/managed-by": "argocd"},
            },
        ]

    def list_applications(self) -> list[Application]:
        """Return all Argo CD applications known to the server."""
        apps = [
            Application(
                name=str(item["name"]),
                namespace=str(item["namespace"]),
                sync_status=str(item["sync"]),
                health_status=str(item["health"]),
                revision=str(item["revision"]),
                labels=dict(item.get("labels", {})),  # type: ignore[arg-type]
            )
            for item in self._request("/api/v1/applications")
        ]
        logger.info("listed %d argocd applications", len(apps))
        return apps
