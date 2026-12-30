# CloudMart Architecture

## Architecture Type

Microservices-based application deployed on a local KIND Kubernetes cluster.

## Deployment Flow

Developer
→ GitHub
→ GitHub Actions
→ Docker Hub
→ GitOps Configuration
→ Argo CD
→ KIND Cluster

## Application Services

1. Frontend
2. API Gateway
3. Auth Service
4. User Service
5. Product Service
6. Cart Service
7. Order Service
8. Payment Service
9. Inventory Service
10. Notification Service

## Infrastructure Components

- KIND Kubernetes
- NGINX Ingress
- PostgreSQL
- Redis
- Prometheus
- Grafana
- Alertmanager

## Initial Design Decisions

- Monorepo architecture
- Python Flask microservices
- Docker containerization
- KIND instead of AWS EKS
- GitHub Actions for CI
- Argo CD for GitOps deployment
- Helm for package management

## Status

Architecture planned. Implementation pending.