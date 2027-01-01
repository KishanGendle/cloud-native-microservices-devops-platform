# Lightweight Python base image
FROM python:3.12-slim

# Avoid Python bytecode files
ENV PYTHONDONTWRITEBYTECODE=1

# Display logs immediately
ENV PYTHONUNBUFFERED=1

# Application directory
WORKDIR /app

# Install dependencies first for Docker layer caching
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app.py .

# Create non-root user
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /app

# Run application as non-root
USER appuser

# Application port
EXPOSE 5003

# Start production WSGI server
CMD ["gunicorn", "--bind", "0.0.0.0:5003", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
