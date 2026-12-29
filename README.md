# CloudOps Task & Incident Platform

[![CI/CD Pipeline](https://github.com/seldomavi1995/cloudops-task-platform/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/seldomavi1995/cloudops-task-platform/actions/workflows/ci-cd.yml)
[![Terraform IaC Check](https://github.com/seldomavi1995/cloudops-task-platform/actions/workflows/terraform.yml/badge.svg)](https://github.com/seldomavi1995/cloudops-task-platform/actions/workflows/terraform.yml)

A **production-grade, end-to-end DevOps reference platform** built around a 3-tier **React + FastAPI + PostgreSQL + Redis** application. Designed to demonstrate real-world cloud engineering practices: container hardening, Kubernetes/Helm orchestration, modular AWS Terraform IaC, automated GitHub Actions CI/CD with Trivy security scanning, and Prometheus/Grafana observability.

---

## Architecture Overview

```mermaid
flowchart LR
    U[Users / Browser] --> ING[Nginx / K8s Ingress]
    ING -->|/| FE[React Frontend<br/>Unprivileged Nginx]
    ING -->|/api, /healthz, /readyz| BE[FastAPI Backend<br/>Non-root Python 3.12]
    BE --> RD[(Redis Cache<br/>ElastiCache in Prod)]
    BE --> PG[(PostgreSQL 16<br/>RDS Multi-AZ in Prod)]
    PROM[Prometheus] -->|scrape /metrics| BE
    GRAF[Grafana Dashboard] --> PROM
```

## Tech Stack Matrix

| Layer | Technology | DevOps Highlights |
| --- | --- | --- |
| **Application** | React 18 (Vite), FastAPI (Python 3.12) | Health/readiness probes (`/healthz`, `/readyz`), graceful Redis fallback, custom Prometheus metrics |
| **Data & Caching** | PostgreSQL 16, Redis 7.4 | Isolated internal network in Compose, StatefulSet + PVC in dev K8s, RDS & ElastiCache in prod |
| **Containers** | Docker (multi-stage), Docker Compose | Non-root UIDs (`10001`, `101`), `no-new-privileges`, built-in `HEALTHCHECK`, Nginx security headers |
| **Orchestration** | Kubernetes (Kind), Helm v3 | `dev`/`prod` overlays, RollingUpdate (`maxUnavailable: 0`), HPA, PDB, zero-trust NetworkPolicy |
| **Cloud IaC (AWS)** | Terraform >= 1.7 | Reusable `vpc`, `ecr`, `eks`, and `data` modules; encrypted KMS/AES256; Multi-AZ prod |
| **CI/CD & Security** | GitHub Actions, GHCR, Trivy, Dependabot | Automated lint (`ruff`), `pytest`, frontend build, Helm lint, Compose check, Trivy image & IaC scans |
| **Observability** | Prometheus, Grafana | Golden signals (RPS, P95 latency, 5xx error rate), cache hit ratio, alert rules, provisioned dashboard |

---

## Quickstart (Local — 1 Command)

Requires Docker Desktop / Docker Engine with Compose v2.

```bash
cp .env.example .env
make up
```

| Service | URL | Credentials |
| --- | --- | --- |
| React UI (via Nginx) | http://localhost:3000 | — |
| FastAPI Swagger Docs | http://localhost:8000/api/docs | — |
| Prometheus Metrics | http://localhost:8000/metrics | — |
| Prometheus UI | http://localhost:9090 | — |
| Grafana Dashboard | http://localhost:3001 | `admin` / `admin` |

Stop cleanly:

```bash
make down
```

---

## Project Structure

```text
.
├── .github/workflows/       # ci-cd.yml (app, Helm, Trivy, GHCR) & terraform.yml (IaC validation)
├── backend/                 # FastAPI service, Redis cache, Prometheus metrics, pytest suite, Dockerfile
├── frontend/                # React/Vite UI, production Nginx reverse proxy, Dockerfile
├── k8s/
│   ├── kind-config.yaml     # Multi-node local Kind cluster config
│   └── chart/               # Helm chart with dev/prod overlays, HPA, PDB, NetworkPolicy
├── monitoring/              # Prometheus config + SLO alert rules + provisioned Grafana dashboard
├── terraform/
│   ├── modules/             # Reusable AWS modules: vpc, ecr, eks, data
│   └── environments/        # dev and prod compositions
├── docs/
│   ├── ARCHITECTURE.md      # Deep-dive system, CI/CD, K8s & AWS architecture
│   ├── RUNBOOK.md           # Day-2 operations & alert troubleshooting guide
│   └── RESUME_GUIDE.md      # Ready-to-use ATS resume bullets & DevOps interview Q&As
├── docker-compose.yml       # Full 6-service local stack
└── Makefile                 # One-command dev/ops shortcuts
```

---

## Documentation

- **[Architecture Deep-Dive](docs/ARCHITECTURE.md)** — Network topology, security posture, CI/CD flow, and prod scaling design.
- **[Operations Runbook](docs/RUNBOOK.md)** — Local Docker, Kind/Helm deployment, Terraform workflow, and alert response steps.
- **[Resume & Interview Guide](docs/RESUME_GUIDE.md)** — Copy-paste resume bullets and interview Q&As tailored specifically to this project.

## Author

**Abhinandan Das** — [GitHub](https://github.com/seldomavi1995)
