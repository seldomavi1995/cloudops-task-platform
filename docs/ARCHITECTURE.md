# Architecture Deep-Dive

## 1. CI/CD Pipeline Flow

```mermaid
flowchart TD
    P[Push / Pull Request to main] --> L[Backend: Ruff Lint + Pytest]
    P --> F[Frontend: Node 22 Vite Build]
    P --> H[Helm Lint + Template dev/prod + Compose Check]
    L --> B[Docker Buildx Multi-Stage Build]
    F --> B
    H --> B
    B --> T[Trivy Container Vulnerability Scan]
    T -->|main branch push| G[Push Tagged Images to GHCR]
    P -->|terraform/** changes| TF[Terraform fmt + init + validate + Trivy IaC Scan]
```

## 2. Container Security Hardening

- **Backend (`python:3.12-slim`)**: Multi-stage build isolates build tooling; runtime runs as UID/GID `10001` (`appuser`) with `readOnlyRootFilesystem: true` and dropped Linux capabilities in Kubernetes.
- **Frontend (`nginxinc/nginx-unprivileged:1.27-alpine`)**: Static Vite bundle served as UID `101` on unprivileged port `8080`, adding `X-Frame-Options`, `X-Content-Type-Options`, and `Referrer-Policy` headers.
- **Network Isolation**: In Docker Compose, PostgreSQL and Redis sit on an `internal: true` network (`data-net`). In Kubernetes, a `NetworkPolicy` restricts ingress on ports `5432` and `6379` exclusively to pods labeled `app.kubernetes.io/component: backend`.

## 3. AWS Production Topology (Terraform)

```mermaid
flowchart TB
    subgraph VPC["AWS VPC (10.20.0.0/16 - 3 AZs)"]
        subgraph PUB["Public Subnets"]
            ALB[ALB / Nginx Ingress]
            NAT[NAT Gateways]
        end
        subgraph PRIV["Private App Subnets"]
            EKS[Amazon EKS Cluster<br/>KMS-encrypted Secrets + Managed Node Group]
        end
        subgraph DATA["Isolated Data Subnets"]
            RDS[(RDS PostgreSQL 16<br/>Multi-AZ, Encrypted)]
            EC[(ElastiCache Redis<br/>TLS + Failover)]
        end
    end
    ECR[(Amazon ECR<br/>Immutable Tags + Scan-on-Push)] -. pulls .-> EKS
    ALB --> EKS
    EKS --> RDS
    EKS --> EC
```

## 4. Environment Separation Strategy

| Aspect | `dev` | `prod` |
| --- | --- | --- |
| NAT Gateways | 1 (cost-optimized) | 1 per AZ (high availability) |
| EKS Nodes | `t3.medium` (1–3 nodes) | `t3.large` (3–8 nodes) |
| Database / Cache | Single-AZ (`db.t4g.micro`) | Multi-AZ failover + deletion protection |
| Helm Data Tier | In-cluster Postgres StatefulSet + Redis | External AWS RDS + ElastiCache TLS |
| Helm Scaling | 1 replica, HPA/PDB off | 3 backend replicas, HPA (3–12), PDB (`minAvailable: 2`) |
