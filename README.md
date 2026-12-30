# CloudMart — Cloud Native Microservices DevOps Platform

CloudMart is a production-style DevOps learning and portfolio project designed to demonstrate the complete lifecycle of a microservices-based application, from source code development to automated deployment, security scanning, monitoring, and incident troubleshooting.

## Project Overview

The application consists of 10 independent microservices deployed on a local Kubernetes cluster using KIND.

The main objective is to implement an end-to-end DevOps, DevSecOps, GitOps, and SRE workflow without requiring paid cloud infrastructure.

## Architecture

```text
Developer
    |
    v
GitHub
    |
    v
GitHub Actions — CI
    |
    +-- Unit Testing
    +-- Code Quality
    +-- Security Scanning
    +-- Docker Build
    +-- Docker Hub
    |
    v
GitOps Configuration
    |
    v
Argo CD — Continuous Deployment
    |
    v
KIND Kubernetes Cluster
    |
    +-- 10 Microservices
    +-- PostgreSQL
    +-- Redis
    +-- NGINX Ingress
    |
    v
Prometheus + Grafana + Alertmanager
```

## Microservices

| Service | Responsibility | Planned Port |
|---|---|---|
| Frontend | Web user interface | 3000 |
| API Gateway | API routing | 8000 |
| Auth Service | Authentication and JWT | 5001 |
| User Service | User management | 5002 |
| Product Service | Product catalog | 5003 |
| Cart Service | Shopping cart | 5004 |
| Order Service | Order management | 5005 |
| Payment Service | Simulated payment processing | 5006 |
| Inventory Service | Stock management | 5007 |
| Notification Service | Notifications | 5008 |

## Technology Stack

- **Programming:** Python, Flask
- **Version Control:** Git, GitHub
- **CI:** GitHub Actions
- **Containers:** Docker, Docker Compose
- **Container Registry:** Docker Hub
- **Kubernetes:** KIND
- **Package Management:** Helm
- **GitOps:** Argo CD
- **Ingress:** NGINX
- **Database:** PostgreSQL, Redis
- **Code Quality:** SonarQube, Ruff
- **Security:** Trivy, pip-audit, Gitleaks
- **Monitoring:** Prometheus, Grafana
- **Alerting:** Alertmanager
- **Automation:** Bash, Makefile
- **Testing:** Pytest, Locust

## Repository Structure

```text
.
├── .github/workflows
├── services
├── shared
├── infrastructure
├── kubernetes
├── helm
├── gitops
├── monitoring
├── database
├── security
├── scripts
├── tests
├── docs
├── screenshots
├── docker-compose.yml
├── Makefile
└── README.md
```

## Development Roadmap

- [x] Architecture planning
- [ ] Project foundation
- [ ] First Flask microservice
- [ ] All 10 microservices
- [ ] Docker containerization
- [ ] Docker Compose
- [ ] KIND cluster setup
- [ ] Kubernetes deployment
- [ ] Database and persistent storage
- [ ] Ingress configuration
- [ ] GitHub Actions CI
- [ ] DevSecOps integration
- [ ] Helm charts
- [ ] Argo CD GitOps
- [ ] Prometheus and Grafana
- [ ] Alertmanager and Slack
- [ ] SRE troubleshooting labs
- [ ] Automation and documentation

## Learning Objectives

- Build and deploy independent microservices.
- Implement automated CI/CD pipelines.
- Manage Kubernetes workloads and networking.
- Implement GitOps-based deployments.
- Integrate security into the software delivery lifecycle.
- Monitor application and infrastructure health.
- Troubleshoot common production-style incidents.
- Automate repetitive operational tasks.

## Project Status

**Phase 0 — Project Foundation**

This repository is under active development. Features will be implemented incrementally.

## Disclaimer

This is a local production-style learning project, not a production-certified e-commerce platform. Payment processing will be simulated.

## License

To be selected.
