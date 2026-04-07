from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # OpenAI / Claude
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    ai_provider: str = "openai"  # "openai" or "anthropic"
    ai_model: str = "gpt-4o-mini"  # or "claude-haiku-4-5-20251001"

    # Evolution API (WhatsApp)
    evolution_api_url: str = "http://localhost:8080"
    evolution_api_key: str = ""
    evolution_instance: str = "minha-empresa"

    # Bot config
    bot_name: str = "Assistente"
    max_history_messages: int = 10
    webhook_secret: str = ""

    # Redis (opcional)
    redis_url: str = ""

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
