# Self-Healing Kubernetes Platform

Resume-ready SRE project: watches pods and services, auto-heals failures, logs incidents, and sends notifications — **100% free and open source**.

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Demo App   │────▶│  Health Checker  │────▶│  FastAPI Backend │
│  (crashes)  │     │  (Python/K8s)    │     │  (incidents DB)  │
└─────────────┘     └────────┬─────────┘     └────────┬────────┘
                             │                         │
                    restart / delete pod              │
                             │                         ▼
                    ┌────────▼─────────┐     ┌─────────────────┐
                    │ Webhook / Email  │     │ React Dashboard │
                    └──────────────────┘     └─────────────────┘
```

## Free stack (no paid cloud)

| Component | Tool | Cost |
|-----------|------|------|
| Kubernetes | [Kind](https://kind.sigs.k8s.io/) or Minikube | Free |
| Health checker | Python + `kubernetes` client | Free |
| Backend | FastAPI + SQLite | Free |
| Frontend | React + Vite | Free |
| Notifications | Discord/Slack webhook, optional SMTP | Free tier |

## Quick start (local, no cluster)

```powershell
cd self-healing-platform
docker compose up --build
```

- Dashboard: http://localhost:5173
- API: http://localhost:8000/docs

## Full demo on Kubernetes (Kind)

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (free)
- [Kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation): `choco install kind` or download binary
- [kubectl](https://kubernetes.io/docs/tasks/tools/)

### 1. Create cluster

```powershell
.\scripts\setup-kind.ps1
```

### 2. Deploy platform

```powershell
.\scripts\deploy.ps1
```

### 3. Trigger a failure (demo)

```powershell
kubectl exec -n self-healing deploy/demo-app -- curl -s http://localhost:8080/crash
```

Watch the dashboard — you should see an incident, pod restart, and a webhook notification (if configured).

### 4. Port-forward UI

```powershell
kubectl port-forward -n self-healing svc/frontend 5173:80
kubectl port-forward -n self-healing svc/backend 8000:8000
```

## Notifications (free)

Copy `.env.example` to `.env` and set **one** of:

- `WEBHOOK_URL` — Discord or Slack incoming webhook (free)
- `SMTP_*` — Gmail with [App Password](https://support.google.com/accounts/answer/185833) (free)

## Resume bullets

- Built a self-healing K8s operator-style service that detects `CrashLoopBackOff` and failed readiness probes, restarts workloads, and records structured incidents.
- Designed incident API and real-time dashboard for SRE visibility (MTTR-oriented workflow).
- Integrated alert fan-out via webhooks with idempotent healing actions and RBAC least-privilege.

## Project layout

```
self-healing-platform/
├── backend/          # FastAPI + SQLite incidents API
├── frontend/         # React dashboard
├── health-checker/   # K8s watcher + auto-heal + notify
├── demo-app/         # Intentionally fragile demo workload
├── k8s/              # Manifests
└── scripts/          # Kind setup & deploy
```

## License

MIT
