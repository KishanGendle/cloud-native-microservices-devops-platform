# CloudMart Notification Service

## Description

Notification Service manages simulated email
and SMS notifications for CloudMart.

## Technology Stack

- Python 3.12
- Flask
- PyJWT
- Pytest
- Gunicorn
- Docker

## Features

- Email notification simulation
- SMS notification simulation
- Order notifications
- Payment notifications
- Welcome notifications
- Notification history
- Retry failed notifications
- JWT authentication
- Application logging

## Port

5008

## API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /health |
| POST | /notifications |
| GET | /notifications |
| GET | /notifications/<id> |
| POST | /notifications/<id>/retry |

## Notification Lifecycle

FAILED -> SENT (after successful retry)

FAILED -> FAILED (after unsuccessful retry)

## Run Unit Tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v
```

## Build Docker Image

```bash
docker build -t cloudmart-notification:v1 .
```

## Future Improvements

- SMTP integration
- AWS SES integration
- SMS provider integration
- RabbitMQ or Kafka integration
- Automatic retry with backoff
- PostgreSQL persistence
- Prometheus metrics
- Kubernetes deployment