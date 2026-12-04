# Troubleshooting: Manager Pod Still Uses Old Mount Config

## Symptom

ArgoCD shows sync completed, but new CI jobs still mount the old path or do not mount the PVC.

## Checks

Developer path (ArgoCD UI, SSO read-only): open the runner Application (for example `gitlab-runner-<arch>`) → resource tree → manager Deployment → **Live Manifest** (pod template annotations, volume mounts) and its ReplicaSet/Pod age; the runner ConfigMap → **Live Manifest** for the generated `config.toml`. Then run a small diagnostic CI job that prints `findmnt -T <mount-path>`.

`gitlab-runner` is not a `staging-*` namespace, so the kubectl below is 运维执行 (SRE only):

```bash
kubectl -n gitlab-runner get deploy
kubectl -n gitlab-runner describe deploy <runner-manager-deployment>
kubectl -n gitlab-runner get configmap | grep runner
```

Check a new job pod (运维执行; developers use the diagnostic job log instead):

```bash
kubectl -n gitlab-runner describe pod <job-pod> | grep -A5 -B5 '<mount-path>'
```

## Likely Cause

The Helm values changed, but the manager Deployment did not roll. Existing manager pods may keep old runner configuration.

## Fix

The restart is a write: file an Ops Todo through [Ops escalation](../../cicd-developer/references/ops-escalation.md) (resource: runner manager Deployment and cluster; reason: values changed but manager did not roll; acceptance: a new diagnostic job mounts the expected path). Or add a checksum annotation pattern to the chart if this recurs.

```bash
# 运维执行
kubectl -n gitlab-runner rollout restart deployment/<runner-manager-deployment>
kubectl -n gitlab-runner rollout status deployment/<runner-manager-deployment>
```

## Prevention

After ArgoCD sync, trigger a small diagnostic job and check the mounted path before merging the business project MR.
