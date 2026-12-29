# Day-2 Operations Runbook

## 1. Local Deployment (Docker Compose)

```bash
cp .env.example .env
make up
curl -s http://localhost:8000/readyz | jq
```

Expected output:

```json
{"status":"ready","database":"ok","redis":"ok"}
```

## 2. Local Kubernetes Deployment (Kind + Helm)

```bash
make kind-up
make helm-dev
kubectl get pods -n cloudops
kubectl port-forward -n cloudops svc/cloudops-cloudops-platform-frontend 8080:80
```

Clean up:

```bash
make kind-down
```

## 3. AWS Provisioning Workflow (Terraform)

> **Never commit `terraform.tfvars` or state files.** Use S3 + DynamoDB remote state for teams.

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out=tfplan
terraform apply tfplan
```

Deploy production Helm release against EKS:

```bash
aws eks update-kubeconfig --region ap-south-1 --name cloudops-prod-eks
helm upgrade --install cloudops k8s/chart \
  --namespace cloudops --create-namespace \
  -f k8s/chart/values-prod.yaml
```

## 4. Alert Response Playbook

### `CloudOpsBackendDown` (Critical)
1. Check pod health: `kubectl get pods -n cloudops -l app.kubernetes.io/component=backend`
2. Inspect recent events/logs: `kubectl describe pod -n cloudops <pod>` and `kubectl logs -n cloudops <pod> --previous`
3. Confirm `/readyz` is not failing due to database connectivity or secret mismatch.

### `CloudOpsHighErrorRate` (Critical, >5% 5xx for 3m)
1. Check recent deployments: `helm history cloudops -n cloudops`
2. Roll back immediately if correlated with a release: `helm rollback cloudops <revision> -n cloudops`
3. Inspect Prometheus query `sum(rate(cloudops_http_requests_total{status_code=~"5.."}[5m])) by (path)` to isolate failing routes.

### `CloudOpsHighLatencyP95` (Warning, >300ms for 5m)
1. Check Redis cache hit ratio panel in Grafana (`cloudops-overview` dashboard).
2. Check HPA scaling status: `kubectl get hpa -n cloudops`.
3. Inspect PostgreSQL slow queries and connection saturation.
