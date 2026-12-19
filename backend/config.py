from pydantic_settings import BaseSettings
from typing import Literal


class Settings(BaseSettings):
    # LLM
    llm_provider: Literal["groq", "openai", "anthropic", "ollama"] = "groq"
    llm_model: str = "groq/openai/gpt-oss-20b"
    groq_api_key: str = ""
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # Local embedding models
    hf_clip_model_id: str = "openai/clip-vit-base-patch32"
    text_embedding_model_id: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Qdrant
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    # Drop & recreate collections when dim ≠ CLIP (e.g. after switching from OpenAI 1536 → CLIP 512)
    qdrant_recreate_on_dim_mismatch: bool = True

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    # Storage
    upload_dir: str = "./uploads"
    max_upload_mb: int = 500

    class Config:
        env_file = ".env"


settings = Settings()