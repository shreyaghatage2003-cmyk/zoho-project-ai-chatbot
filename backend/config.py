from pydantic_settings import BaseSettings
from functools import lru_cache
import os


class Settings(BaseSettings):
    zoho_client_id: str = ""
    zoho_client_secret: str = ""
    zoho_redirect_uri: str = "http://localhost:8000/auth/callback"
    zoho_accounts_url: str = "https://accounts.zoho.com"
    zoho_api_base: str = "https://projectsapi.zoho.com/restapi"
    secret_key: str = "changeme-secret-key-replace-in-prod"
    database_url: str = "sqlite+aiosqlite:///./chatbot.db"
    groq_api_key: str = ""
    frontend_url: str = "http://localhost:3000"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    return Settings(_env_file="backend/.env")
