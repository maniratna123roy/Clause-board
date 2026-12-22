"""Settings loaded from environment variables with safe local defaults."""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = REPO_ROOT / "database" / "data" / "workspace.db"
    blob_dir: Path = REPO_ROOT / "database" / "data" / "blobs"
    key_dir: Path = REPO_ROOT / "database" / "data" / "keys"
    master_key: str = ""
    session_ttl_hours: int = 12
    allowed_origins: str = "http://localhost:3000"
    dev_tools: bool = False
    ai_provider: str = "demo"
    allow_external_ai: bool = False
    max_upload_mb: int = 10

    @field_validator("database_path", "blob_dir", "key_dir", mode="before")
    @classmethod
    def _anchor_to_repo(cls, value):
        if isinstance(value, str) and not Path(value).is_absolute():
            return REPO_ROOT / value
        return value

    @property
    def origins(self) -> tuple[str, ...]:
        return tuple(o.strip() for o in self.allowed_origins.split(",") if o.strip())


def get_settings() -> Settings:
    return Settings()
