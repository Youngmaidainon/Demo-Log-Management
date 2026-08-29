"""Application configuration loaded from environment variables."""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """All configurable settings for the backend application."""

    # ── PostgreSQL ────────────────────────────────────────────
    postgres_user: str = "log_management"
    postgres_password: str = "change_me_in_production"
    postgres_db: str = "log_management"
    postgres_host: str = "postgres"
    postgres_port: int = 5432

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ── JWT / Auth ────────────────────────────────────────────
    jwt_secret_key: str = "super-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 8

    # ── Default Admin ─────────────────────────────────────────
    default_admin_user: str = "admin"
    default_admin_password: str = "admin"

    # ── Alerting ──────────────────────────────────────────────
    alert_webhook_url: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: str = "alerts@log_management.local"

    # ── Ingest ────────────────────────────────────────────────
    syslog_udp_port: int = 514
    syslog_tcp_port: int = 514
    batch_watch_dir: str = "/data/ingest"
    batch_poll_interval: int = 30
    vector_token: str = "super-secret-vector-token"

    # ── Retention ─────────────────────────────────────────────
    retention_days: int = 7

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


# Singleton settings instance
settings = Settings()
