.PHONY: help up down logs test lint build kind-up kind-down helm-dev helm-prod tf-validate

help: ## Show available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-18s\033[0m %s\n", $$1, $$2}'

up: ## Start full 3-tier + Prometheus + Grafana stack locally
	docker compose up --build -d

down: ## Stop and remove local stack containers
	docker compose down

logs: ## Tail Docker Compose logs
	docker compose logs -f --tail=100

test: ## Run backend pytest suite
	cd backend && python -m pytest -v

lint: ## Run Ruff linter on backend
	cd backend && ruff check app tests

build: ## Build production Docker images locally
	docker build -t cloudops-backend:local ./backend
	docker build -t cloudops-frontend:local ./frontend

kind-up: ## Create local multi-node Kind Kubernetes cluster
	kind create cluster --config k8s/kind-config.yaml

kind-down: ## Delete local Kind cluster
	kind delete cluster --name cloudops-local

helm-dev: ## Deploy Helm chart using dev overlay
	helm upgrade --install cloudops k8s/chart --namespace cloudops --create-namespace -f k8s/chart/values-dev.yaml

helm-prod: ## Dry-run render Helm chart using prod overlay
	helm template cloudops k8s/chart --namespace cloudops -f k8s/chart/values-prod.yaml

tf-validate: ## Format-check and validate dev & prod Terraform stacks
	terraform fmt -check -recursive terraform/
	cd terraform/environments/dev && terraform init -backend=false && terraform validate
	cd terraform/environments/prod && terraform init -backend=false && terraform validate
