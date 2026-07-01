from typing import Literal
from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application Settings configuration class.
    Loads and validates environment variables from the .env file using Pydantic Settings.
    """
    # Configure Pydantic to read from the .env file in the current root directory
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore"
    )

    # Core Application Settings
    PROJECT_NAME: str = "AI Executive Assistant"
    ENV: Literal["development", "testing", "production"] = "development"
    API_V1_STR: str = "/api/v1"

    # PostgreSQL Database Configuration
    POSTGRES_SERVER: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    POSTGRES_PORT: int = 5432

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        """
        Dynamically constructs the SQLAlchemy database connection URL.
        """
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    # LLM Provider Configuration
    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.1-8b-instant"
    
    OPENAI_API_KEY: str | None = None
    GEMINI_API_KEY: str | None = None

    # Google Credentials (OAuth 2.0)
    GOOGLE_CLIENT_ID: str
    GOOGLE_CLIENT_SECRET: str
    GOOGLE_REDIRECT_URI: str
    GOOGLE_PROJECT_ID: str


import os

# Instantiate settings so it acts as a global singleton across the application
settings = Settings()

# Allow HTTP redirect URIs during local testing (Google OAuth normally requires HTTPS)
if settings.ENV != "production":
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

