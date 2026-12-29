# Resume & DevOps Interview Guide

Use this sheet when updating your resume and preparing for DevOps / Cloud / SRE interviews.

---

## 1. Ready-to-Use Resume Bullet Points

Copy and adapt 3–5 bullets under **Projects → CloudOps Task & Incident Platform**:

- **End-to-End CI/CD & DevSecOps**: Built automated GitHub Actions pipelines running Python linting (`ruff`), `pytest`, Vite production builds, Helm chart validation, **Trivy** container/IaC vulnerability scans, and multi-stage image publishing to **GHCR**.
- **Container Hardening & Local Stack**: Containerized a 3-tier **React + FastAPI + PostgreSQL + Redis** application with multi-stage Dockerfiles, non-root execution (`UID 10001`/`101`), `readOnlyRootFilesystem`, healthchecks, and network-isolated Docker Compose.
- **Kubernetes & Helm Engineering**: Authored a reusable **Helm v3** chart supporting `dev` and `prod` overlays with zero-downtime RollingUpdates (`maxUnavailable: 0`), liveness/readiness probes, **HPA** autoscaling, **PodDisruptionBudgets**, and zero-trust **NetworkPolicies**.
- **AWS Infrastructure as Code (Terraform)**: Designed modular, multi-environment Terraform (`vpc`, `ecr`, `eks`, `data`) provisioning a 3-AZ VPC, KMS-encrypted EKS cluster, immutable scan-on-push ECR repos, and encrypted Multi-AZ RDS PostgreSQL & ElastiCache Redis.
- **Observability & SRE**: Instrumented FastAPI with custom **Prometheus** golden-signal metrics (RPS, P50/P95 latency, 5xx rate, Redis cache hit ratio), configured SLO alert rules, and provisioned an automated **Grafana** dashboard.

---

## 2. High-Probability Interview Questions (With Answers Tied to This Repo)

1. **Why do you have both `/healthz` and `/readyz` probes?**
   - `/healthz` (liveness) checks only whether the process is responsive so Kubernetes restarts wedged containers without cascading restarts during a DB blip.
   - `/readyz` (readiness) verifies PostgreSQL connectivity (`SELECT 1`) and degrades gracefully when Redis is down, removing unhealthy pods from Service traffic without killing them.

2. **How did you harden your Docker containers?**
   - Multi-stage builds exclude compilers/build deps from final images, minimal base images (`python:3.12-slim`, `nginx-unprivileged:1.27-alpine`), non-root UIDs, `allowPrivilegeEscalation: false`, `capabilities: drop: ["ALL"]`, `readOnlyRootFilesystem: true` with `/tmp` emptyDir, and Trivy scanning in CI.

3. **How do you prevent `prod` Terraform changes from accidentally breaking `dev`?**
   - Separate environment root modules (`terraform/environments/dev` and `prod`) consuming shared versioned-structure modules (`terraform/modules/*`), separate remote state keys, `single_nat_gateway=true` for dev cost savings vs. per-AZ NAT + Multi-AZ RDS/Redis with `deletion_protection=true` in prod.

4. **Explain how your Kubernetes deployment handles zero-downtime releases and node maintenance.**
   - `RollingUpdate` with `maxUnavailable: 0` and `maxSurge: 1` waits until new pods pass `/readyz` before terminating old pods; `PodDisruptionBudget` (`minAvailable: 2` in prod) protects availability during voluntary drains/upgrades.

5. **What happens if Redis goes down in production?**
   - The `CacheClient` fails open, increments `cloudops_cache_operations_total{result="error"}`, logs a warning, and falls back directly to PostgreSQL so user traffic continues while Grafana/Prometheus reflects the cache hit drop.

6. **How would you take this project to the next level in an interview discussion?**
   - Mention adding **ArgoCD** for GitOps continuous delivery, **External Secrets Operator** with AWS Secrets Manager (eliminating plain values in Helm), **OIDC-based GitHub-to-AWS authentication** (no long-lived AWS keys), and **OpenTelemetry** distributed tracing.

---

## 3. Recommended Portfolio Checklist

- [ ] Verify both GitHub Actions badges in `README.md` are **green**.
- [ ] Run `make up` locally, create 2–3 tasks, hit the API, and add screenshots of the React UI and Grafana dashboard into `docs/screenshots/` and embed them in `README.md`.
- [ ] Pin `cloudops-task-platform` to the top of your GitHub profile (`seldomavi1995`).
- [ ] Link `https://github.com/seldomavi1995/cloudops-task-platform` directly on your resume header and LinkedIn Featured section.
