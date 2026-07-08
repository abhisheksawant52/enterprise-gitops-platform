# Enterprise GitOps Platform

> A control plane on top of Argo CD that reconciles desired vs. live state,
> enforces GitOps guardrails, and standardizes multi-tenant onboarding.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![CI](https://github.com/abhisheksawant52/enterprise-gitops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/abhisheksawant52/enterprise-gitops-platform/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![Helm](https://img.shields.io/badge/Helm-3-0F1689.svg)](https://helm.sh/)
[![Argo CD](https://img.shields.io/badge/Argo%20CD-GitOps-EF7B4D.svg)](https://argo-cd.readthedocs.io/)

## Overview

Enterprise GitOps Platform is a lightweight, stateless control plane that sits
alongside [Argo CD](https://argo-cd.readthedocs.io/) to give platform teams a
single, opinionated interface for operating GitOps at scale. Rather than
replacing Argo CD, it augments it: it reads live application state, compares it
against the desired baseline declared in Git, and surfaces drift and policy
violations through a small, well-documented HTTP API.

It is built for **platform / DevEx engineers** who need to enforce consistent
guardrails (required ownership labels, immutable image tags), onboard new teams
without hand-crafting namespaces and Argo CD projects, and expose reconciliation
health to dashboards and automation.

The platform ships everything needed to run it in production: a multi-stage
container image, a fully-featured Helm chart, Kustomize overlays, and both
Kyverno and OPA/Rego policies so guardrails are enforced in-cluster as well as
in code.

## Architecture

```mermaid
flowchart LR
    subgraph Git["Git (source of truth)"]
        Repo[[App & config repos]]
    end

    subgraph Cluster["Kubernetes cluster"]
        Argo[Argo CD]
        subgraph CP["gitops-platform control plane"]
            API[FastAPI API<br/>/health /ready]
            Recon[Reconciler]
            Policy[Policy engine]
            Tenant[Tenant registry]
        end
        Kyverno[Kyverno / OPA policies]
        Workloads[Tenant workloads]
    end

    Users[Platform engineers / CI] -->|HTTP| API
    Repo -->|desired state| Argo
    Argo -->|live state| API
    API --> Recon
    Recon --> Policy
    API --> Tenant
    Policy -.mirrors.-> Kyverno
    Argo -->|sync| Workloads
    Kyverno -->|admission| Workloads
```

**Components**

- **FastAPI API** — health/readiness probes plus endpoints for applications,
  reconciliation, policy violations, and tenant onboarding.
- **Reconciler** — compares Argo CD live state against the `Synced`/`Healthy`
  desired baseline and reports drift.
- **Policy engine** — in-process guardrails (require-labels, disallow-latest-tag)
  mirroring the declarative Kyverno/OPA policies.
- **Tenant registry** — derives namespaces, labels, and Argo CD project names.
- **Argo CD client** — thin API wrapper (stubbed for offline/testing use).

## Features

- Desired-vs-live drift detection across all Argo CD applications.
- Policy gates enforced both in code and in-cluster (Kyverno + OPA/Rego).
- Multi-tenant onboarding with DNS-safe slugs and per-environment namespaces.
- Structured JSON logging and Kubernetes-native liveness/readiness probes.
- Production-ready Helm chart: HPA, PDB, NetworkPolicy, non-root securityContext.
- Kustomize base + `dev`/`prod` overlays for GitOps self-management.
- Hardened container image: multi-stage build, non-root user, healthcheck.

## Tech Stack

| Layer | Technology |
| ----- | ---------- |
| Language | Python 3.11 / 3.12 |
| API framework | FastAPI + Uvicorn |
| Config | pydantic-settings |
| Packaging | setuptools (PEP 621) |
| Container | Docker (multi-stage, distroless-style slim) |
| Deployment | Helm 3, Kustomize |
| Policy | Kyverno, OPA/Rego (conftest) |
| GitOps engine | Argo CD |
| CI | GitHub Actions |

## Getting Started

### Prerequisites

- Python 3.11+
- (Optional) Docker, Helm 3, and a Kubernetes cluster with Argo CD

### Install

```bash
git clone https://github.com/abhisheksawant52/enterprise-gitops-platform.git
cd enterprise-gitops-platform
make install
```

### Configuration

Copy the example environment file and adjust as needed:

```bash
cp .env.example .env
```

All variables are prefixed with `GITOPS_` (see [Configuration](#configuration)).

### Run

```bash
# Start the API (defaults to http://0.0.0.0:8000)
gitops-platform

# or during development
uvicorn gitops_platform.main:app --reload
```

Then:

```bash
curl http://127.0.0.1:8000/health
curl -X POST http://127.0.0.1:8000/api/v1/reconcile
```

### Test & lint

```bash
make lint
make test
make helm-lint
```

## Project Structure

```text
enterprise-gitops-platform/
├── src/gitops_platform/       # Python control plane
│   ├── main.py                # FastAPI app (/health, /ready, API)
│   ├── config.py              # pydantic-settings configuration
│   ├── logging_config.py      # structured logging
│   ├── argocd_client.py       # Argo CD API wrapper
│   ├── reconciler.py          # desired-vs-live reconciliation
│   ├── policy.py              # in-process policy gates
│   └── tenant.py              # multi-tenant onboarding
├── tests/                     # pytest suite
├── charts/gitops-platform/    # Helm chart
├── kustomize/                 # base + dev/prod overlays
├── policies/                  # Kyverno + OPA/Rego guardrails
├── docs/                      # ADRs and runbooks
├── Dockerfile                 # multi-stage, non-root
├── pyproject.toml
└── .github/workflows/ci.yml
```

## Configuration

| Variable | Default | Description |
| -------- | ------- | ----------- |
| `GITOPS_APP_NAME` | `gitops-platform` | Service name in logs/health. |
| `GITOPS_ENVIRONMENT` | `dev` | Deployment environment. |
| `GITOPS_LOG_LEVEL` | `INFO` | Root log level. |
| `GITOPS_LOG_JSON` | `true` | Emit structured JSON logs. |
| `GITOPS_HOST` | `0.0.0.0` | Bind address. |
| `GITOPS_PORT` | `8000` | Bind port. |
| `GITOPS_ARGOCD_SERVER` | `https://argocd-server.argocd.svc:443` | Argo CD API base URL. |
| `GITOPS_ARGOCD_TOKEN` | _(empty)_ | Argo CD API bearer token. |
| `GITOPS_ARGOCD_VERIFY_TLS` | `true` | Verify Argo CD TLS. |
| `GITOPS_RECONCILE_INTERVAL_SECONDS` | `180` | Reconcile interval. |
| `GITOPS_POLICY_ENABLED` | `true` | Enforce policy gates. |
| `GITOPS_POLICY_DIR` | `policies` | Policy directory. |

See [`.env.example`](.env.example) for the full list.

## Deployment

### Helm

```bash
helm upgrade --install gitops-platform charts/gitops-platform \
  --namespace gitops-platform --create-namespace \
  --set image.tag=0.1.0
```

The chart renders a Deployment, Service, ServiceAccount, optional Ingress, HPA,
PodDisruptionBudget, and NetworkPolicy — all matching the container's port
`8000` and image `ghcr.io/abhisheksawant52/gitops-platform`.

### Kustomize

```bash
kubectl apply -k kustomize/overlays/dev    # or overlays/prod
```

### Policies

```bash
kubectl apply -f policies/kyverno/          # Kyverno ClusterPolicies
conftest test --policy policies/opa rendered.yaml
```

See [`docs/runbooks/deployment.md`](docs/runbooks/deployment.md) for a full
runbook and [`docs/adrs/`](docs/adrs) for design decisions.

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our
[Code of Conduct](CODE_OF_CONDUCT.md) before opening a pull request.

## Security

Please review our [Security Policy](SECURITY.md) for how to report
vulnerabilities. Do not open public issues for security reports.

## License

Distributed under the [MIT License](LICENSE). © 2026 Abhishek Sawant.
