# Self-Healing Kubernetes Platform

A **production-style SRE automation system** for Kubernetes. Detect unhealthy pods (`CrashLoopBackOff`, failed probes) and services (no endpoints), trigger automatic restarts with intelligent cooldown logic, record structured incident logs, and route alerts through Discord/Slack/SMTP.

**Zero infrastructure cost** — runs on Kind (lightweight Kubernetes), Docker Compose, or any K8s cluster. Entire demo deployable on a laptop.

---

## Dashboard Preview

![Self-Healing SRE Dashboard](docs/dashboard.png)

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Port Reference](#port-reference)
- [Prerequisites](#prerequisites)
- [Run Locally](#run-locally)
- [Run on Kubernetes (Kind)](#run-on-kubernetes-kind)
- [Access the Stack](#access-the-stack)
- [What Gets Monitored](#what-gets-monitored)
- [Healing Actions](#healing-actions)
- [Configuration](#configuration)
- [Notifications](#notifications)
- [Project Structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Resume / Portfolio Highlights](#resume--portfolio-highlights)
- [License](#license)

---

## Features

- **Continuous pod health monitoring** — detects `CrashLoopBackOff`, failed liveness/readiness probes, and pod restarts
- **Service endpoint monitoring** — alerts when services have zero healthy endpoints
- **Automatic healing actions** — delete pod, rollout restart with per-resource cooldown (120s) to prevent flapping
- **Incident logging** — structured SQLite database: timestamp, pod/service, error, action taken, result
- **SRE operations dashboard** — React UI with live incident feed, healed count, critical incident volume, 24h metrics
- **Intelligent alerting** — Discord/Slack webhooks, optional SMTP email, with idempotent actions
- **RBAC least-privilege** — dedicated service accounts with minimal permissions
- **FastAPI REST API** — full CRUD on incidents, health status, manual healing triggers
- **Docker Compose + Kind** — one-command local demo or production-grade Kind cluster deployment

---

## Architecture

### High-level flow

The **Health Checker** continuously watches Kubernetes for unhealthy pods and services. When a failure is detected, it triggers a **healing action** (delete pod or rollout restart), logs the incident to **SQLite**, and routes notifications through webhooks or email.

```mermaid
flowchart TB
    subgraph K8s["Kubernetes Cluster"]
        DemoApp["Demo App Pod<br/>(intentionally fragile)"]
        Service["Service<br/>(monitors endpoints)"]
        API["API Pod<br/>(FastAPI)"]
    end

    subgraph Checker["Health Checker"]
        Monitor["Continuous Monitor<br/>(Python + K8s client)"]
        Heal["Healing Logic<br/>(delete / rollout restart)"]
        Cooldown["Cooldown<br/>(per-resource 120s)"]
    end

    subgraph Storage["Persistence"]
        DB["SQLite<br/>(incident logs)"]
    end

    subgraph Notify["Notifications"]
        Discord["Discord Webhook"]
        Slack["Slack Webhook"]
        Email["SMTP Email"]
    end

    subgraph UI["User Interface"]
        Dashboard["React Dashboard<br/>:5173"]
        APIDoc["FastAPI Docs<br/>:8000/docs"]
    end

    DemoApp -->|pod status| Monitor
    Service -->|endpoints check| Monitor
    Monitor -->|detects failure| Heal
    Heal -->|action| DemoApp
    Heal -->|cooldown logic| Cooldown
    Heal -->|log incident| DB
    Heal -->|fan-out| Discord
    Heal -->|fan-out| Slack
    Heal -->|fan-out| Email
    DB -->|query| Dashboard
    DB -->|query| APIDoc
    API -->|serves| Dashboard

    classDef app fill:#e8f4fd,stroke:#1a73e8
    classDef logic fill:#fef7e0,stroke:#f9ab00
    classDef storage fill:#f0f0f0,stroke:#666
    classDef ui fill:#e8f5e9,stroke:#2e7d32
    class DemoApp,Service,API app
    class Monitor,Heal,Cooldown logic
    class DB storage
    class Dashboard,APIDoc ui
```

### ASCII overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Your Kubernetes Cluster                         │
│                                                                          │
│   ┌──────────────────────────────────────────────────────────────┐    │
│   │                    Control Plane (Kind)                       │    │
│   │                                                               │    │
│   │  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐   │    │
│   │  │  Demo App    │  │  Health      │  │  FastAPI Backend │   │    │
│   │  │  Pod         │  │  Checker Pod │  │  Pod (API)       │   │    │
│   │  │  :8080       │  │  (monitors)  │  │  :8000           │   │    │
│   │  │  (crashes)   │  │              │  │  /api/incidents  │   │    │
│   │  └──────┬───────┘  └──────┬───────┘  └────────┬─────────┘   │    │
│   │         │                 │                    │             │    │
│   │         └─────────────────┼────────────────────┘             │    │
│   │                           │ watches + heals                  │    │
│   │                  ┌────────▼─────────┐                        │    │
│   │                  │  SQLite DB (PVC) │                        │    │
│   │                  │ incident logs    │                        │    │
│   │                  └──────────────────┘                        │    │
│   │                           │                                  │    │
│   │                restart/log/notify                            │    │
│   │                           │                                  │    │
│   └───────────────────────────┼──────────────────────────────────┘    │
│                               │                                        │
│                 ┌─────────────┼─────────────┐                         │
│                 │             │             │                         │
│         ┌───────▼────┐  ┌────▼────┐  ┌────▼────┐                 │
│         │  Discord   │  │  Slack   │  │  SMTP   │                 │
│         │  Webhook   │  │  Webhook │  │  Email  │                 │
│         └────────────┘  └──────────┘  └─────────┘                 │
│                                                                          │
│         ┌────────────────────────┐      ┌──────────────────┐           │
│         │  React Dashboard       │      │  Browser DevTools│           │
│         │  http://localhost:5173 │      │  API: :8000/docs │           │
│         └────────────────────────┘      └──────────────────┘           │
└─────────────────────────────────────────────────────────────────────────┘
```

### Why this design?

| Layer | Role |
|-------|------|
| **Health Checker** | Continuous K8s API watcher; detects failures in real-time, triggers healing actions immediately. |
| **Healing Logic** | Decision engine with per-resource cooldown (120s) to prevent restart storms (flapping); RBAC-scoped. |
| **SQLite DB** | Structured incident log: pod, service, error type, action, timestamp, result. Single source of truth for SRE. |
| **FastAPI API** | RESTful incident CRUD, health status queries, manual healing triggers. Full audit trail. |
| **React Dashboard** | Real-time incident feed, healed count, critical incidents in 24h, SRE metrics for on-call visibility. |
| **Notifications** | Discord/Slack webhooks or SMTP email — route alerts to on-call teams instantly, only when needed. |

---

## Port Reference

All services are accessible via **localhost** (Docker Compose) or **port-forward** (Kind).

| Port | Service | Protocol | Purpose |
|------|---------|----------|---------|
| **5173** | React Dashboard | HTTP | SRE operations dashboard; live incident feed, metrics. |
| **8000** | FastAPI Backend | HTTP | REST API (`/api/incidents`, `/api/health`); auto-doc at `/docs`. |
| **8080** | Demo App | HTTP | Intentionally fragile test workload; endpoint `/crash` simulates failure. |

### Internal vs external (Kind)

- **From your browser:** use `kubectl port-forward` to expose ports locally.
- **Inside cluster:** services communicate via DNS (e.g., `backend:8000`, `frontend:80`).

### Security note for production

Default SQLite DB is unencrypted. For production:
- Use PostgreSQL with SSL instead of SQLite.
- Add authentication/TLS to FastAPI (e.g., OAuth2, mTLS).
- Restrict Webhook URLs to private VPC endpoints.
- Rotate SMTP credentials; use environment secrets (K8s Secrets) instead of `.env`.

---

## Prerequisites

| Requirement | Notes |
|-------------|--------|
| **Docker** 20.10+ | [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Windows/macOS |
| **Docker Compose** v2+ | Included with Docker Desktop |
| **Kind (optional)** | [Kind quick-start](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) for full K8s demo |
| **kubectl (optional)** | [Install kubectl](https://kubernetes.io/docs/tasks/tools/) if running on Kind |
| **RAM** | 2 GB minimum (4 GB comfortable for Kind cluster) |
| **Disk** | ~1 GB for images + volumes |

---

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/TruptiKanade09/self-healing-platform.git
cd self-healing-platform
```

### 2. Start the stack (Docker Compose)

```bash
docker compose up --build
```

This launches:
- **React Dashboard:** http://localhost:5173
- **FastAPI API:** http://localhost:8000 (docs at `/docs`)
- **Demo App:** http://localhost:8080 (health endpoint)
- **Health Checker:** runs in background (logs to stdout)

### 3. Trigger a failure (demo)

```bash
# In another terminal, crash the demo app
curl http://localhost:8080/crash
```

Watch the dashboard — you should see:
- ✅ Incident logged
- ✅ Pod restart triggered (after 2-5 seconds)
- ✅ Dashboard updates with healed status

### 4. Verify containers

```bash
docker compose ps
```

Expected output:

```
NAME           STATUS      PORTS
frontend       Up 2m       0.0.0.0:5173->80/tcp
backend        Up 2m       0.0.0.0:8000->8000/tcp
demo-app       Up 2m       0.0.0.0:8080->8000/tcp
health-check   Up 2m       (no ports)
```

---

## Run on Kubernetes (Kind)

### 1. Create a Kind cluster

```powershell
# Windows PowerShell
.\scripts\setup-kind.ps1

# Linux / macOS
./scripts/setup-kind.sh
```

This creates a 1-control + 2-worker cluster named `self-healing`.

Verify:

```bash
kubectl cluster-info --context kind-self-healing
kubectl get nodes
```

### 2. Deploy the platform

```powershell
# Windows
.\scripts\deploy.ps1

# Linux / macOS
./scripts/deploy.sh
```

This deploys all services to the `self-healing` namespace.

Verify deployment:

```bash
kubectl get pods -n self-healing
kubectl get svc -n self-healing
```

All pods should be **Running**.

### 3. Trigger a failure (demo)

```bash
# Get into the demo app pod
kubectl exec -n self-healing -it $(kubectl get pod -n self-healing -l app=demo-app -o jsonpath='{.items[0].metadata.name}') -- bash

# Inside pod, trigger crash
curl -s http://localhost:8080/crash
```

Watch the logs:

```bash
kubectl logs -n self-healing -f deploy/health-checker
kubectl logs -n self-healing -f deploy/demo-app
```

Expected behavior:
- Pod crashes → logs `CrashLoopBackOff`
- Health Checker detects failure
- Pod is restarted (delete + recreate)
- Incident is logged
- Notification is sent (if configured)

### 4. Port-forward UI

```bash
# Terminal 1: Dashboard
kubectl port-forward -n self-healing svc/frontend 5173:80

# Terminal 2: API docs
kubectl port-forward -n self-healing svc/backend 8000:8000

# Terminal 3: Demo app (optional)
kubectl port-forward -n self-healing svc/demo-app 8080:8000
```

Then open:
- **Dashboard:** http://localhost:5173
- **API Docs:** http://localhost:8000/docs
- **Demo App:** http://localhost:8080

---

## Access the Stack

| Component | URL | Purpose |
|-----------|-----|---------|
| **React Dashboard** | http://localhost:5173 | SRE incident feed, metrics, manual healing triggers |
| **FastAPI Docs** | http://localhost:8000/docs | REST API exploration, test endpoints |
| **FastAPI Base** | http://localhost:8000 | API root (redirects to `/docs`) |
| **Demo App** | http://localhost:8080 | Test workload; `/crash` endpoint to trigger failures |
| **API: List Incidents** | `GET http://localhost:8000/api/incidents` | Fetch all logged incidents (JSON) |
| **API: Health Status** | `GET http://localhost:8000/api/health` | Current cluster health snapshot |

---

## What Gets Monitored

| Category | Signals Monitored |
|----------|------------------|
| **Pod Health** | `CrashLoopBackOff`, `ImagePullBackOff`, failed liveness probe, failed readiness probe, restart count > threshold |
| **Service Health** | Endpoints count = 0 (no healthy backends), service not ready |
| **Deployment Health** | Desired replicas ≠ ready replicas, failed rollout |
| **Node Health** | Node NotReady, node MemoryPressure, node DiskPressure |

---

## Healing Actions

| Failure Type | Action | Cooldown |
|-------------|--------|----------|
| **Pod CrashLoopBackOff** | Delete pod (kubelet recreates from ReplicaSet) | 120s per pod |
| **Pod failed probe** | Rollout restart (fresh pod template) | 120s per Deployment |
| **Service 0 endpoints** | Alert only (no auto-heal; manual intervention) | N/A |
| **Manual trigger** | Via API `/api/incidents/{id}/heal` | Respected per-resource |

**Cooldown Logic:**
- After healing a pod, don't attempt another heal on the same pod for 120 seconds.
- Prevents restart storms if the root cause is still present (e.g., bad image).
- Allows time for observability to catch logs and metrics.

---

## Configuration

### Environment Variables

Create `.env` file in project root (see `.env.example`):

```ini
# FastAPI
API_HOST=0.0.0.0
API_PORT=8000

# Health Checker
K8S_NAMESPACE=self-healing
CHECK_INTERVAL_SECONDS=10
COOLDOWN_SECONDS=120

# Notifications (pick one or more)
WEBHOOK_URL=https://discord.com/api/webhooks/YOUR_DISCORD_WEBHOOK_URL
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_TO=on-call@example.com
```

### Kubernetes Secrets (production)

Instead of `.env`, use K8s Secrets:

```bash
kubectl create secret generic self-healing-config \
  --from-literal=WEBHOOK_URL=https://... \
  --from-literal=SMTP_PASSWORD=... \
  -n self-healing
```

Mount in Deployment:

```yaml
env:
  - name: WEBHOOK_URL
    valueFrom:
      secretKeyRef:
        name: self-healing-config
        key: WEBHOOK_URL
```

---

## Notifications

### Discord (recommended for on-call)

1. Create a Discord server / channel.
2. **Webhooks** → New Webhook → copy URL.
3. Set `WEBHOOK_URL` in `.env`.

**Sample notification:**
```
🚨 CRITICAL: Pod demo-app-xyz crashed (CrashLoopBackOff)
Action: Restarted pod (delete + recreate)
Status: HEALED ✅
Timestamp: 2024-06-03T15:23:45Z
```

### Slack

1. Go to **Slack App Directory** → Create New App.
2. Enable **Incoming Webhooks** → Add New Webhook.
3. Set `SLACK_WEBHOOK_URL` in `.env`.

### Email (SMTP)

1. Enable SMTP (e.g., Gmail: [App Passwords](https://support.google.com/accounts/answer/185833)).
2. Set `SMTP_SERVER`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_TO` in `.env`.

---

## Project Structure

```
self-healing-platform/
├── backend/                 # FastAPI + SQLite incidents API
│   ├── main.py             # FastAPI app entry point
│   ├── models.py           # Incident, Health SQLAlchemy models
│   ├── db.py               # SQLite connection & init
│   └── Dockerfile          # FastAPI image
├── frontend/               # React dashboard
│   ├── src/
│   │   ├── App.jsx         # Incident feed, metrics
│   │   ├── components/     # Dashboard panels
│   │   └── api/            # API client
│   ├── vite.config.js      # Vite build config
│   └── Dockerfile          # React/Nginx image
├── health-checker/         # Kubernetes watcher
│   ├── checker.py          # Main health check loop
│   ├── k8s_client.py       # K8s API helper
│   ├── healing.py          # Pod delete / rollout restart logic
│   ├── cooldown.py         # Per-resource cooldown tracking
│   ├── notifier.py         # Discord/Slack/SMTP fan-out
│   └── Dockerfile          # Health Checker image
├── demo-app/               # Intentionally fragile test workload
│   ├── app.py             # Flask app with /crash endpoint
│   └── Dockerfile         # Demo app image
├── k8s/                    # Kubernetes manifests
│   ├── namespace.yaml      # self-healing namespace
│   ├── deployments.yaml    # frontend, backend, checker, demo
│   ├── services.yaml       # expose services
│   ├── rbac.yaml          # ServiceAccount + RBAC rules
│   └── pvc.yaml           # SQLite PersistentVolumeClaim
├── docker-compose.yml      # Local development stack
├── scripts/
│   ├── setup-kind.ps1     # Create Kind cluster (Windows)
│   ├── setup-kind.sh      # Create Kind cluster (Linux/macOS)
│   ├── deploy.ps1         # Deploy to Kind (Windows)
│   └── deploy.sh          # Deploy to Kind (Linux/macOS)
├── .env.example           # Configuration template
└── README.md              # This file
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `docker compose up` fails to build | Ensure Docker Desktop is running; try `docker system prune -a` to free space |
| Dashboard shows no incidents | Wait 1–2 minutes for health checker to initialize; check logs: `docker compose logs health-check` |
| Kind cluster won't create | Ensure Docker is running; if *paging file too small* (Windows), free RAM and restart Docker Desktop |
| Pod never restarts after `/crash` | Check health checker logs: `kubectl logs -n self-healing -f deploy/health-checker` |
| API returns 500 error | Check backend logs: `docker compose logs backend` or `kubectl logs -n self-healing -f deploy/backend` |
| Webhook notifications not sending | Verify `.env` URL is correct; test with `curl -X POST -H "Content-Type: application/json" -d '{"content":"test"}' YOUR_WEBHOOK_URL` |

### Useful commands

```bash
# Docker Compose
docker compose ps
docker compose logs -f [service]
docker compose down -v              # wipe DB and restart clean

# Kubernetes (Kind)
kubectl get pods -n self-healing
kubectl logs -n self-healing deploy/health-checker -f
kubectl describe pod -n self-healing [pod-name]
kubectl delete ns self-healing      # delete entire namespace

# Port-forward
kubectl port-forward -n self-healing svc/frontend 5173:80
kubectl port-forward -n self-healing svc/backend 8000:8000
```

---

## Resume / Portfolio Highlights

Copy/adapt for LinkedIn, resume, or README:

- Designed and deployed a **self-healing Kubernetes operator-style service** that detects unhealthy pods (`CrashLoopBackOff`, failed probes) and services (zero endpoints), triggers **automatic remediation** (delete pod, rollout restart), and logs all **incidents to SQLite**.
- Built **FastAPI REST API** with full CRUD on incident logs; integrated incident history queries into React dashboard for **SRE visibility**.
- Implemented **intelligent cooldown logic** (per-resource 120s) to prevent **restart storms** while enabling rapid failure recovery; designed **RBAC least-privilege** service accounts.
- Developed **React operations dashboard** with real-time incident feed, healed count, critical incident volume (24h), and manual healing triggers for on-call teams.
- Integrated **alert fan-out** via Discord/Slack webhooks and optional SMTP using idempotent, deduplicated notifications.
- Deployed on **Kind lightweight Kubernetes** and Docker Compose locally — entire demo runs with **zero infrastructure cost**, one command, reproducible.

---

## Tech Stack

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?logo=react&logoColor=black)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)

---

## Author

**Trupti Gajendra Kanade** — [@TruptiKanade09](https://github.com/TruptiKanade09)

If this project helped you, consider giving the repo a ⭐.

---
