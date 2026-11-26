"""Конфигурация сервера: значения читаются из окружения и файла .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Значения основного стенда; пароль читается только из .env / окружения.
    db_host: str = "serveryp01"
    db_port: int = 5433
    db_name: str = "user_isp231_18"
    db_user: str = "user_isp231_18"
    db_password: str = ""
    db_schema: str = "ads"

    secret_key: str = "dev-secret-change-me"
    token_ttl_hours: int = 8

    # Явный список источников сайта; при отдельном статическом сервере
    # дополнительный адрес задаётся через ADS_CORS_ORIGINS в .env.
    cors_origins: str = (
        "http://127.0.0.1:8000,http://localhost:8000,"
        "http://127.0.0.1:5500,http://localhost:5500,"
        "http://serveryp01:8000,http://localhost:8080,http://127.0.0.1:8080"
    )
    reports_dir: Path = Path("reports_out")

    model_config = SettingsConfigDict(
        env_prefix="ADS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def dsn(self) -> str:
        return (
            f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
            f"user={self.db_user} password={self.db_password} "
            f"options=-csearch_path={self.db_schema},public"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
