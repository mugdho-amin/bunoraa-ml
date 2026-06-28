from contextlib import asynccontextmanager
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.api.v1.api import api_router
from app.core.config import settings
from app.grpc_server import server as grpc_server


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.START_GRPC_IN_API:
        grpc_thread = threading.Thread(target=grpc_server.serve, daemon=True)
        grpc_thread.start()
    yield


openapi_url = f"{settings.API_V1_STR}/openapi.json" if settings.OPENAPI_ENABLED else None

app = FastAPI(
    title=settings.PROJECT_NAME,
    docs_url="/docs" if settings.OPENAPI_ENABLED else None,
    redoc_url="/redoc" if settings.OPENAPI_ENABLED else None,
    openapi_url=openapi_url,
    lifespan=lifespan,
)

if settings.allowed_hosts and "*" not in settings.allowed_hosts:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS and "*" not in settings.cors_allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/health")
def health_check():
    return {"status": "healthy", "grpc_port": 50051}
