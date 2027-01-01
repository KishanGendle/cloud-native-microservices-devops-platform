# Product Service

Product Service is the first microservice of the CloudMart e-commerce platform.

## Technology

- Python 3.12
- Flask
- Gunicorn
- Pytest
- Docker

## Port

`5003`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/products` | List products |
| GET | `/products/<id>` | Get product |
| POST | `/products` | Create product |
| PUT | `/products/<id>` | Update product |
| DELETE | `/products/<id>` | Delete product |
| GET | `/metrics` | Prometheus metrics placeholder |

## Local Setup

```bash
cd services/product-service

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

python app.py
```

## Run Tests

```bash
python -m pytest tests/ -v
```

## Docker Build

```bash
docker build -t cloudmart-product:v1 .
```

## Docker Run

```bash
docker run -d \
  --name product-service \
  -p 5003:5003 \
  cloudmart-product:v1
```

## Test Health

```bash
curl http://localhost:5003/health
```

## Current Storage

Products are currently stored in Python memory.

PostgreSQL integration will be implemented in a later phase.

## Status

Initial implementation.