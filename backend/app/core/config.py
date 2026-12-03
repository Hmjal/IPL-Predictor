"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Centralised runtime configuration."""

    app_name: str = "IPL AI Win Predictor API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    log_level: str = "INFO"

    model_artifacts_dir: Path = REPO_ROOT / "ml" / "artifacts"
    expected_schema_version: str = "1.0.0"

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "ipl_predictor"

    live_api_enabled: bool = False
    live_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
