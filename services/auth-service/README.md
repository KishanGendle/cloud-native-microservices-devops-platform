
# Auth Service

Authentication microservice for CloudMart.

## Technology
- Python 3.12
- Flask
- PyJWT
- Werkzeug
- Gunicorn
- Pytest
- Docker

## Port
5001

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Health check |
| POST | /auth/register | Register user |
| POST | /auth/login | User login |
| GET | /auth/me | Protected profile |

## Local Setup

```bash
pip install -r requirements.txt

export JWT_SECRET="local-development-secret-key-1234567890"

python app.py
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Docker Build

```bash
docker build -t cloudmart-auth:v1 .
```

## Docker Run

```bash
docker run -d \
  --name cloudmart-auth \
  -p 5001:5001 \
  -e JWT_SECRET="local-development-secret-key-1234567890" \
  cloudmart-auth:v1
```

## Current Storage

User information is temporarily stored in memory.

PostgreSQL integration will be implemented later.