from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    app_name: str = "CloudOps Task Platform API"
    app_version: str = "1.0.0"
    environment: str = "local"
    database_url: str = "postgresql://cloudops:cloudops@postgres:5432/cloudops"
    redis_url: str = "redis://redis:6379/0"
    cache_ttl_seconds: int = 30
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
