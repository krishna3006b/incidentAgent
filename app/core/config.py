from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Search for root directory containing .env
CURRENT_DIR = Path(__file__).resolve().parent
ROOT_DIR = CURRENT_DIR.parent.parent
PARENT_ROOT_DIR = ROOT_DIR.parent

ENV_FILE = ROOT_DIR / ".env"
if not ENV_FILE.exists() and (PARENT_ROOT_DIR / ".env").exists():
    ENV_FILE = PARENT_ROOT_DIR / ".env"


class Settings(BaseSettings):
    """
    Core application configuration with strict validation and circuit breaker defaults.
    """

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE) if ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # General metadata
    PROJECT_NAME: str = "IncidentPilot API"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = Field(
        default="development", description="Environment stage: development, staging, production"
    )
    LOG_LEVEL: str = Field(default="INFO", description="Logging verbosity")
    LOG_JSON_FORMAT: bool = Field(
        default=False, description="Enable structured JSON logs for production"
    )

    # API Keys & DB URLs
    GROQ_API_KEY: str = Field(default="", description="API Key for Groq Llama LLM inference")
    SUPABASE_URL: str = Field(default="", description="Supabase project URL")
    SUPABASE_KEY: str = Field(default="", description="Supabase API key")
    REDIS_URL: str = Field(default="redis://localhost:6379", description="Redis connection URL")

    # Target Repository & Webhooks
    TARGET_REPO: str = Field(
        default="krishna3006b/ordering-system",
        description="Default repository for automated investigations",
    )
    GITHUB_TOKEN: str = Field(
        default="", description="GitHub personal access token for PR dispatch"
    )
    GITHUB_WEBHOOK_SECRET: str = Field(
        default="", description="HMAC secret for GitHub webhook validation"
    )
    SLACK_SIGNING_SECRET: str = Field(
        default="", description="HMAC secret for Slack webhook validation"
    )
    ENFORCE_WEBHOOK_SECRETS: bool = Field(
        default=True, description="Strictly validate incoming webhook HMAC signatures"
    )

    # Circuit Breakers & Financial Safety Caps
    MAX_INCIDENT_BUDGET_USD: float = Field(
        default=5.00, ge=0.50, le=50.00, description="Max dollar spend per incident"
    )
    MAX_AGENT_STEPS: int = Field(
        default=15, ge=1, le=50, description="Max LangGraph execution transitions"
    )
    MAX_FIX_ATTEMPTS: int = Field(
        default=3, ge=1, le=10, description="Max automated repair iterations"
    )


settings = Settings()
