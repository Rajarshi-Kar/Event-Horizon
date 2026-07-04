from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="EH_")

    broker_id: int = 1
    data_dir: Path = Path("./data")
    default_partitions: int = 3
    default_replication_factor: int = 1
    segment_max_bytes: int = 64 * 1024 * 1024
    retention_ms: int = 7 * 24 * 60 * 60 * 1000
    heartbeat_interval_ms: int = 3000
    heartbeat_timeout_ms: int = 9000

    database_url: str = "postgresql+asyncpg://eventhorizon:eventhorizon@localhost:5432/eventhorizon"
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"


settings = Settings()
