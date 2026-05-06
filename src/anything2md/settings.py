from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "anything2md"
    host: str = "127.0.0.1"
    port: int = 8080
    upload_dir: Path = Path(".anything2md/uploads")
    output_dir: Path = Path(".anything2md/outputs")
    default_knowledge_base: str = "default"

    model_config = SettingsConfigDict(env_prefix="ANYTHING2MD_")


settings = Settings()
