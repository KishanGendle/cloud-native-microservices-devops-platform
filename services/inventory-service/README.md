# CloudMart Inventory Service

## Description

Inventory Service manages product stock and
reservations in the CloudMart microservices platform.

## Technology Stack

- Python 3.12
- Flask
- PyJWT
- Pytest
- Gunicorn
- Docker

## Features

- Create product inventory
- View product stock
- Restock products
- Reserve inventory
- Confirm reservations
- Release reservations
- Prevent insufficient stock
- JWT authentication
- Health monitoring
- Application logging

## Port

5007

## API Endpoints

| Method | Endpoint |
|--------|----------|
| GET | /health |
| POST | /inventory |
| GET | /inventory |
| GET | /inventory/<product_id> |
| PUT | /inventory/<product_id> |
| POST | /inventory/reserve |
| POST | /inventory/confirm |
| POST | /inventory/release |
| GET | /inventory/reservations |

## Stock Lifecycle

RESERVED -> CONFIRMED

RESERVED -> RELEASED

## Run Unit Tests

```bash
pip install -r requirements.txt
python -m pytest tests/ -v