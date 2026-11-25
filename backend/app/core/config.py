from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"

    postgres_db: str = "reviewops"
    postgres_user: str = "reviewops"
    postgres_password: str
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    llm_api_key: str = ""
    llm_model: str = ""

    uploads_dir: Path = Path("data/uploads")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
