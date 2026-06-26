import os
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Load configuration settings from environment variables
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    PROJECT_NAME: str = "AI Asset Management System"
    ENV: Literal["development", "production", "test"] = "development"
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@db:5432/asset_management"

    # AI Configurations
    OPENAI_API_KEY: str = "mock-key-for-skeleton"
    OPENAI_MODEL: str = "gpt-4o"


# Instantiate settings instance
settings = Settings()
