
# CloudMart Order Service

Order Service manages customer orders and their lifecycle.

## Tech Stack

- Python
- Flask
- JWT
- Gunicorn
- Docker
- Pytest
- PostgreSQL (planned)

## Features

- Create order
- View all orders
- View individual order
- Update order status
- Cancel order
- Calculate total amount
- JWT authentication
- Order ownership validation
- UUID order IDs
- UTC timestamps
- Health check

## Port

5005

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| POST | /orders | Create order |
| GET | /orders | Get all user orders |
| GET | /orders/<id> | Get order |
| PATCH | /orders/<id>/status | Update status |
| DELETE | /orders/<id> | Cancel order |

## Order Lifecycle

```text
PENDING
   |
CONFIRMED
   |
PROCESSING
   |
SHIPPED
   |
DELIVERED
```

Pending and confirmed orders can also be cancelled.

## Local Setup

```bash
pip install -r requirements.txt

export JWT_SECRET="local-development-secret-key-1234567890"

python app.py
```

## Unit Testing

```bash
python -m pytest tests/ -v
```

## Build Docker Image

```bash
docker build -t cloudmart-order:v1 .
```

## Health Check

```bash
curl http://localhost:5005/health
```

## Future Improvements

- PostgreSQL persistence
- Cart Service integration
- Payment Service integration
- Inventory validation
- Idempotency support
- Prometheus metrics
- Distributed tracing