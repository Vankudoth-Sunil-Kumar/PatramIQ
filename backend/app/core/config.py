"""Application configuration for PatramIQ."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed application settings.

    Secrets (such as HF_TOKEN or API keys) are never serialized to frontend responses.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PatramIQ"
    app_subtitle: str = "The Visual Intelligence Layer for Documents"
    app_env: Literal["development", "production", "test"] = "development"
    log_level: str = "INFO"
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    database_url: str = "sqlite:///./data/patramiq.db"

    # Patram 1.5 Configuration
    patram_mode: Literal["vllm_openai", "huggingface_local", "fixture"] = "fixture"
    patram_model_id: str = "bharatgenai/Patram1.5-7B"
    patram_api_base_url: str = "http://localhost:8000/v1"
    patram_api_key: str = Field(default="", repr=False)
    hf_token: str = Field(default="", repr=False)
    patram_timeout_seconds: int = 120
    patram_max_retries: int = 2
    patram_max_new_tokens: int = 2048

    # Retrieval & Chunking
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    top_k_dense: int = 10
    top_k_bm25: int = 10
    top_k_final: int = 5
    chunk_max_chars: int = 1200
    chunk_overlap_chars: int = 150

    # Grounded Answer Generation
    answer_generator_mode: Literal[
        "patram_vllm", "openai_compatible", "extractive_grounded"
    ] = "extractive_grounded"
    answer_api_base_url: str = ""
    answer_api_key: str = Field(default="", repr=False)
    answer_model_name: str = ""
    abstention_min_score: float = 0.28

    # Storage & PDF Processing paths
    upload_dir: Path = Path("./data/uploads")
    rendered_pages_dir: Path = Path("./data/rendered_pages")
    index_dir: Path = Path("./data/index")
    max_upload_size_mb: int = 25
    pdf_render_dpi: int = 150

    def ensure_directories(self) -> None:
        """Create required local storage directories if they do not exist."""
        for directory in (
            self.upload_dir,
            self.rendered_pages_dir,
            self.index_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.removeprefix("sqlite:///"))
            if db_path.parent and str(db_path.parent) != ".":
                db_path.parent.mkdir(parents=True, exist_ok=True)

    def safe_public_summary(self) -> dict:
        """Return non-secret configuration details safe for UI and health endpoints."""
        return {
            "app_name": self.app_name,
            "app_env": self.app_env,
            "patram_mode": self.patram_mode,
            "patram_model_id": self.patram_model_id,
            "patram_api_configured": bool(self.patram_api_base_url),
            "hf_token_configured": bool(self.hf_token),
            "embedding_model_name": self.embedding_model_name,
            "answer_generator_mode": self.answer_generator_mode,
            "top_k_final": self.top_k_final,
            "abstention_min_score": self.abstention_min_score,
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    settings = Settings()
    settings.ensure_directories()
    return settings
