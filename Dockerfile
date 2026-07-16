FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

COPY protos/ protos/
RUN python -m grpc_tools.protoc \
    -I./protos \
    --python_out=./app/grpc_server \
    --grpc_python_out=./app/grpc_server \
    ./protos/ml_service.proto

FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

COPY --from=builder /root/.local /root/.local

ENV PATH=/root/.local/bin:$PATH

COPY app/ app/
COPY --from=builder /app/app/grpc_server/ app/grpc_server/
COPY supervisord.conf .

RUN mkdir -p /app/logs registry models_data \
    && adduser --uid 1000 --disabled-password --gecos '' appuser \
    && chown -R appuser:appuser /app

RUN find /app -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

USER appuser

EXPOSE 7860
EXPOSE 50051

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/health', timeout=5)" || exit 1

CMD ["supervisord", "-c", "/app/supervisord.conf"]
