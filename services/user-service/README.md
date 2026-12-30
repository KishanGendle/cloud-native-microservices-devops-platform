# CloudMart User Service

Flask-based microservice for managing user profiles.

## Features

- Create user profile
- Get current user profile
- Update profile
- Delete profile
- JWT authentication
- Health check endpoint

## Local Setup

```bash
pip install -r requirements.txt

export JWT_SECRET="local-development-secret-key-1234567890"

python app.py