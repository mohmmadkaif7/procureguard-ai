from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "ProcureGuard AI"
PROJECT_TITLE = "Multi-Agent AI Framework for Ethical and Legally Compliant Procurement"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    OLLAMA_URL: str = "http://127.0.0.1:11434"
    MODEL_NAME: str = "llama3.2:3b"
    OLLAMA_TIMEOUT_SECONDS: int = Field(150, ge=15, le=600)
    OLLAMA_CONNECT_TIMEOUT_SECONDS: int = Field(5, ge=1, le=60)
    OLLAMA_QUEUE_TIMEOUT_SECONDS: int | None = Field(None, ge=1, le=1200)
    OLLAMA_CONNECT_RETRIES: int = Field(1, ge=0, le=2)
    OLLAMA_STRUCTURED_RETRIES: int = Field(1, ge=0, le=2)
    OLLAMA_KEEP_ALIVE: str = "5m"
    OLLAMA_PRELOAD: bool = False
    FRONTEND_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def frontend_origins(self) -> list[str]:
        return [origin.strip() for origin in self.FRONTEND_ORIGINS.split(",") if origin.strip()]


settings = Settings()
