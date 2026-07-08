"""Enterprise GitOps Platform control plane.

A lightweight control plane that reconciles desired cluster state declared in
Git against the live state reported by Argo CD, evaluates policy guardrails, and
manages multi-tenant onboarding.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
