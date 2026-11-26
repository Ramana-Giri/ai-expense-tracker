from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    mongodb_uri: str = "mongodb://127.0.0.1:27017"
    mongodb_database: str = "ai_expense_tracker"
    secret_key: str = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7
    frontend_url: str = "http://localhost:5173"
    developer_emails: str = ""
    finance_mcp_developer_email: str = ""
    tesseract_cmd: str = ""
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    max_statement_size_mb: int = 20
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def developer_email_set(self) -> set[str]:
        return {
            value.strip().lower()
            for value in self.developer_emails.split(",")
            if value.strip()
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
