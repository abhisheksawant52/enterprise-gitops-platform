"""Application configuration via pydantic-settings.

Settings are loaded from environment variables (optionally prefixed with
``GITOPS_``) and an optional ``.env`` file. See ``.env.example`` for the full
list of supported variables.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the GitOps platform control plane."""

    model_config = SettingsConfigDict(
        env_prefix="GITOPS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Service metadata
    app_name: str = Field(default="gitops-platform", description="Service name.")
    environment: str = Field(default="dev", description="Deployment environment.")
    log_level: str = Field(default="INFO", description="Root log level.")
    log_json: bool = Field(default=True, description="Emit structured JSON logs.")

    # HTTP server
    host: str = Field(default="0.0.0.0", description="Bind address.")
    port: int = Field(default=8000, description="Bind port.")

    # Argo CD integration
    argocd_server: str = Field(
        default="https://argocd-server.argocd.svc:443",
        description="Argo CD API server base URL.",
    )
    argocd_token: str = Field(default="", description="Argo CD API bearer token.")
    argocd_verify_tls: bool = Field(
        default=True, description="Verify TLS when talking to Argo CD."
    )

    # Reconciliation
    reconcile_interval_seconds: int = Field(
        default=180, ge=15, description="Interval between reconcile passes."
    )

    # Policy engine
    policy_enabled: bool = Field(default=True, description="Enforce policy gates.")
    policy_dir: str = Field(
        default="policies", description="Directory containing policy definitions."
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached :class:`Settings` instance."""
    return Settings()
