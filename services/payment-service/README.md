
# CloudMart Payment Service

Payment Service manages simulated payment transactions.

## Tech Stack

- Python
- Flask
- PyJWT
- Gunicorn
- Docker
- Pytest
- PostgreSQL (planned)

## Features

- Create simulated payments
- Successful payment simulation
- Failed payment simulation
- Transaction ID generation
- Payment history
- Payment details
- Full refunds
- Duplicate successful payment protection
- JWT authentication
- User payment isolation
- Health check

## Port

5006

## Payment Methods

- UPI
- CARD
- NETBANKING
- WALLET

No real payment credentials are collected.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| POST | /payments | Create payment |
| GET | /payments | Payment history |
| GET | /payments/<id> | Payment details |
| POST | /payments/<id>/refund | Refund payment |

## Payment Lifecycle

SUCCESS -> REFUNDED

FAILED -> Retry with a new payment attempt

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
docker build -t cloudmart-payment:v1 .
```

## Run Docker Container

```bash
docker run -d \
  --name cloudmart-payment \
  -p 5006:5006 \
  -e JWT_SECRET="local-development-secret-key-1234567890" \
  cloudmart-payment:v1
```

## Health Check

```bash
curl http://localhost:5006/health
```

## Future Improvements

- PostgreSQL persistence
- Order Service integration
- Trusted order amount verification
- Idempotency keys
- Payment gateway sandbox integration
- Webhook verification
- Concurrency-safe duplicate prevention
- Prometheus metrics
- Distributed tracing