# CloudMart API Gateway

## Description

Central entry point for CloudMart microservices.

## Technology Stack

- Python 3.12
- Flask
- Requests
- PyJWT
- Gunicorn
- Pytest
- Docker

## Port

5000

## Features

- Reverse proxy
- Request routing
- JWT validation
- Centralized logging
- Request ID propagation
- Timeout handling
- Upstream error handling

## Service Routes

| Gateway Path | Backend |
|---|---|
| /api/auth/* | Auth Service |
| /api/users/* | User Service |
| /api/products/* | Product Service |
| /api/cart/* | Cart Service |
| /api/orders/* | Order Service |
| /api/payments/* | Payment Service |
| /api/inventory/* | Inventory Service |
| /api/notifications/* | Notification Service |

## Run Tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v