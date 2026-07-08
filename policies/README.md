# Policies

GitOps guardrails enforced at admission time and in CI.

| Policy | Engine | Enforces |
| ------ | ------ | -------- |
| `kyverno/require-labels.yaml` | Kyverno | `team` + `app.kubernetes.io/managed-by` labels on workloads |
| `kyverno/disallow-latest-tag.yaml` | Kyverno | Immutable image tags (no `:latest`) |
| `opa/gitops_guardrails.rego` | OPA / conftest | Same rules for CI-time manifest scanning |

The Python control plane (`src/gitops_platform/policy.py`) mirrors these rules as
a fast in-process gate applied before allowing an application to sync.

## Local checks

```bash
# Kyverno (cluster or CLI)
kyverno apply policies/kyverno --resource rendered.yaml

# OPA / conftest
conftest test --policy policies/opa rendered.yaml
```
