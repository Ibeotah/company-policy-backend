### `app/config.py`
# **Job:** Reads settings from environment variables and the `.env` file.
# **Example:** If `PORT` is not set, the value is 8000. If `OLLAMA_MODEL` is missing, the app stops at startup and names the missing setting.



"""Reads all settings from environment variables and the .env file."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ollama_url: str = "http://localhost:11434"
    ollama_model: str
    llm_timeout_seconds: float = 25.0

    qdrant_url: str
    qdrant_api_key: str
    qdrant_collection: str = "policy_chunks"

    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    policy_dir: str = "policies"
    top_k: int = 5
    similarity_threshold: float = 0.35
    auto_index_on_startup: bool = True

    port: int = 8000


@lru_cache
def get_settings() -> Settings:
    return Settings()