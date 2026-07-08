# Runbook: Deploying the GitOps platform

## Prerequisites

- A Kubernetes cluster (1.27+) with Argo CD installed.
- `helm` 3.14+ or `kubectl` with built-in Kustomize.
- An image published to `ghcr.io/abhisheksawant52/gitops-platform`.

## Deploy with Helm

```bash
helm upgrade --install gitops-platform charts/gitops-platform \
  --namespace gitops-platform --create-namespace \
  --set image.tag=0.1.0
```

Verify:

```bash
kubectl -n gitops-platform rollout status deploy/gitops-platform
kubectl -n gitops-platform port-forward svc/gitops-platform 8080:80
curl -fsS http://127.0.0.1:8080/health
```

## Deploy with Kustomize

```bash
kubectl apply -k kustomize/overlays/prod
```

## Rollback

```bash
helm rollback gitops-platform
```

## Common issues

| Symptom | Likely cause | Action |
| ------- | ------------ | ------ |
| Pods `CrashLoopBackOff` | Bad `GITOPS_ARGOCD_SERVER` | Check env / secret values |
| Readiness never passes | Port mismatch | Confirm container port `8000` |
| Sync blocked | Policy violation | Inspect `/api/v1/policy/violations` |
