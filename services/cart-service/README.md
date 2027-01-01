
# CloudMart Cart Service

Cart Service is a Flask-based microservice that manages
customer shopping carts.

## Tech Stack

- Python
- Flask
- JWT
- Gunicorn
- Docker
- Pytest
- Redis (planned)

## Features

- Add products to cart
- View shopping cart
- Update product quantity
- Remove products
- Clear cart
- Calculate total price
- JWT authentication
- Health check
- User cart isolation

## Port

5004

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Health check |
| POST | /cart/items | Add product |
| GET | /cart | View cart |
| PUT | /cart/items/<product_id> | Update quantity |
| DELETE | /cart/items/<product_id> | Remove product |
| DELETE | /cart | Clear cart |

## Local Setup

```bash
pip install -r requirements.txt

export JWT_SECRET="local-development-secret-key-1234567890"

python app.py
```

## Run Unit Tests

```bash
python -m pytest tests/ -v
```

## Build Docker Image

```bash
docker build -t cloudmart-cart:v1 .
```

## Run Docker Container

```bash
docker run -d \
  --name cloudmart-cart \
  -p 5004:5004 \
  -e JWT_SECRET="local-development-secret-key-1234567890" \
  cloudmart-cart:v1
```

## Health Check

```bash
curl http://localhost:5004/health
```

## Future Improvements

- Redis integration
- Product Service integration
- Inventory validation
- Persistent cart storage
- Multiple worker support
- Distributed tracing
- Prometheus metrics