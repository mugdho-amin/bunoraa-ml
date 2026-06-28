FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1
ENV ENVIRONMENT=production

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate protos
RUN python -m grpc_tools.protoc -I./protos --python_out=./app/grpc_server --grpc_python_out=./app/grpc_server ./protos/ml_service.proto

# Create runtime directories and drop privileges
RUN mkdir -p /app/logs \
    && adduser --uid 1000 --disabled-password --gecos '' appuser \
    && chown -R appuser:appuser /app

USER appuser

# HF Spaces expects port 7860
EXPOSE 7860
EXPOSE 50051

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=5)" || exit 1

# Use supervisor to run both FastAPI (health/api) and gRPC server
CMD ["supervisord", "-c", "/app/supervisord.conf"]
