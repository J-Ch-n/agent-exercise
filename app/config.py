"""
Configuration management for the A2A Agent
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os
from fastapi import HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    use_https: bool = False
    ssl_cert_path: Optional[str] = None
    ssl_key_path: Optional[str] = None

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    openai_vision_model: str = "gpt-4o"

    max_message_size: int = 10 * 1024 * 1024  # 10MB
    execution_timeout: int = 30  # seconds
    authorization_token: Optional[str] = None  # Bearer token for API access

    code_exec_timeout: int = 30  # Reduced from 200s for better performance
    allowed_imports: list = [
        "math",
        "random",
        "datetime",
        "json",
        "re",
        "itertools",
        "collections",
        "functools",
        "operator",
        "string",
        "decimal",
        "fractions",
        "statistics",
        "bisect",
        "heapq",
        "copy",
        "hashlib",
        "base64",
        "urllib.parse",
        "uuid",
    ]

    browser_timeout: int = 30
    max_page_size: int = 1024 * 1024

    class Config:
        env_file = ".env"


_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings instance"""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reset_settings():
    """Reset settings for testing"""
    global _settings
    _settings = None


security = HTTPBearer(auto_error=False)


async def verify_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    settings: Settings = Depends(get_settings),
) -> None:
    """
    Verify bearer token authentication
    """
    if not settings.authorization_token:
        return

    if not credentials:
        raise HTTPException(status_code=401, detail="Authorization header missing")

    if credentials.credentials != settings.authorization_token:
        raise HTTPException(status_code=401, detail="Invalid authorization token")
