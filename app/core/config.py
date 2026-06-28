import os
from typing import Optional
from pydantic_settings import BaseSettings


def _csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def _env_bool(key: str, default: bool = False) -> bool:
    value = os.getenv(key)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

class Settings(BaseSettings):
    PROJECT_NAME: str = "Bunoraa ML Service"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "production")
    
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/1")
    DATABASE_URL: Optional[str] = os.getenv("DATABASE_URL", None)
    
    MODEL_REGISTRY_PATH: str = "registry"
    MODELS_DATA_DIR: str = "models_data"
    
    SENTRY_DSN: str = os.getenv("SENTRY_DSN", "")
    CORS_ALLOWED_ORIGINS: str = os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "https://bunoraa.com,https://www.bunoraa.com",
    )
    CORS_ALLOW_CREDENTIALS: bool = _env_bool("CORS_ALLOW_CREDENTIALS", False)
    ALLOWED_HOSTS: str = os.getenv(
        "ALLOWED_HOSTS",
        "localhost,127.0.0.1,*.hf.space,*.spaces.internal.huggingface.tech",
    )
    OPENAPI_ENABLED: bool = _env_bool("OPENAPI_ENABLED", False)
    START_GRPC_IN_API: bool = _env_bool("START_GRPC_IN_API", False)

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def cors_allowed_origins(self) -> list[str]:
        return _csv(self.CORS_ALLOWED_ORIGINS)

    @property
    def allowed_hosts(self) -> list[str]:
        return _csv(self.ALLOWED_HOSTS)
    
    class Config:
        env_file = ".env"

settings = Settings()
