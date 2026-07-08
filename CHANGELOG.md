# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-07-08

### Added

- FastAPI control plane (`src/gitops_platform/`) exposing `/health`, `/ready`,
  application listing, reconciliation, policy, and tenant-onboarding endpoints.
- Reconciler comparing desired vs. live Argo CD application state.
- In-process policy engine (require-labels, disallow-latest-tag) mirroring the
  Kyverno and OPA/Rego policies under `policies/`.
- Multi-tenant onboarding with DNS-safe slugging and Argo CD project derivation.
- Helm chart `charts/gitops-platform` with deployment, service, ingress, HPA,
  service account, network policy, PDB, and helpers.
- Kustomize base plus `dev` and `prod` overlays.
- Multi-stage, non-root `Dockerfile` with a healthcheck and `.dockerignore`.
- Pytest suite, `pyproject.toml`, `requirements.txt`, and `Makefile`.
- Open-source hygiene: LICENSE, CONTRIBUTING, SECURITY, CODE_OF_CONDUCT,
  issue/PR templates, CODEOWNERS, Dependabot, pre-commit hooks, and CI.

[0.1.0]: https://github.com/abhisheksawant52/enterprise-gitops-platform/releases/tag/v0.1.0
