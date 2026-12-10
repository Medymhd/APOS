"""
APOS Core Configuration
"""

import os
from functools import lru_cache
from pydantic import PostgresDsn
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # App
    APP_NAME: str = "APOS Sovereign"
    APP_VERSION: str = "3.0.0"
    DEBUG: bool = False
    
    # Database
    DATABASE_URL: PostgresDsn
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # A2A Protocol
    A2A_VERSION: str = "2026-02-14"
    A2A_HEARTBEAT_INTERVAL: int = 300
    A2A_MIN_TRUST_SCORE: float = 0.85
    
    # ComfyUI
    COMFYUI_ENDPOINT: str = "http://localhost:8188"
    COMFYUI_TIMEOUT: int = 30
    
    # Cloud Media
    FLUX_API_KEY: str = ""
    FLUX_ENDPOINT: str = "https://api.bfl.ml/v1/flux-dev"
    FLUX_TIMEOUT: int = 30
    
    # Storage
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_BUCKET: str = "apos-assets"
    
    # JWT
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    
    # CORS
    CORS_ORIGINS: list = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings"""
    return Settings()


settings = get_settings()
