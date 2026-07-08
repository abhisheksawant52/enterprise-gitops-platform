# ADR-0001: Control-plane architecture

- Status: Accepted
- Date: 2026-07-08

## Context

We need a platform layer on top of Argo CD that reconciles desired versus live
state, enforces GitOps guardrails, and standardizes multi-tenant onboarding.
Teams should not each reinvent policy enforcement or namespace/project layout.

## Decision

Build a small stateless FastAPI control plane packaged as `gitops_platform`:

- `argocd_client` wraps the Argo CD API (subset used for state inspection).
- `reconciler` compares live application state against the desired baseline
  (`Synced` + `Healthy`).
- `policy` implements an in-process gate (require-labels, disallow-latest-tag)
  that mirrors the declarative Kyverno/OPA policies enforced in-cluster.
- `tenant` derives namespaces, labels, and Argo CD `AppProject` names from a
  tenant name.

Deployment is via a Helm chart or Kustomize overlays; policies ship as Kyverno
`ClusterPolicy` and OPA/Rego for defense in depth.

## Consequences

- The control plane is stateless and horizontally scalable (HPA + PDB).
- Policy logic exists in two places (code + cluster); they must be kept in sync,
  which the test suite and CI help guarantee.
- No persistent datastore is required for the initial release.
