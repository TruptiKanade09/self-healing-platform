# Resume & Interview Guide

## One-line project title

**Self-Healing Kubernetes Platform** — SRE-style automation with incident logging and alerting

## Bullet points (copy to resume)

- Designed and implemented a **self-healing Kubernetes platform** using **Kind**, **Python**, and **FastAPI** that detects unhealthy pods (`CrashLoopBackOff`, failed probes) and services (no endpoints), triggers **automatic restarts**, and records structured **incident logs**.
- Built a **React operations dashboard** with live incident feed and SRE metrics (healed count, critical incidents, 24h volume) backed by a REST API and **SQLite** (zero cost).
- Integrated **alert fan-out** via Discord/Slack webhooks and optional SMTP using **RBAC least-privilege** service accounts and cooldown logic to prevent restart storms.

## Talking points for interviews

1. **Why delete pod vs rollout restart?**  
   Delete is fastest for a single bad replica; rollout restart is safer for Deployment-owned pods so all replicas get a fresh template.

2. **How do you avoid flapping?**  
   Per-resource cooldown (120s) before another heal action.

3. **What would you add in production?**  
   Prometheus + Alertmanager, leader election for the checker, OpenTelemetry traces, and PDBs — still can stay on free tier with self-hosted stack.

4. **Cost**  
   Entire demo runs on **Docker + Kind** locally. Optional free CI: GitHub Actions. Optional free hosting for README: GitHub Pages for frontend static demo.

## GitHub README badge ideas

- `Kubernetes` `Python` `FastAPI` `React` `SRE` `Kind`

## Demo video script (2 min)

1. Show architecture diagram in README  
2. `docker compose up` — dashboard empty  
3. `.\scripts\deploy.ps1` — K8s stack up  
4. Port-forward frontend  
5. `wget .../crash` — show incident row + healed=yes  
6. Show Discord webhook notification (optional)

## Push to GitHub (free)

```powershell
cd self-healing-platform
git init
git add .
git commit -m "Initial commit: self-healing Kubernetes platform"
# Create repo on github.com (free), then:
git remote add origin https://github.com/YOUR_USER/self-healing-k8s.git
git push -u origin main
```

Link this repo on your resume and LinkedIn.
