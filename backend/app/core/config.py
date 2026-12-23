from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    app_name: str = "ScamShield AI API"
    app_version: str = "1.0.0"
    environment: str = "development"

    # CORS
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""

    # Optional external integrations
    google_safe_browsing_api_key: str = ""
    llm_provider: str = "openai_compatible"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"

    # Optional Hugging Face transformer
    use_transformer_model: bool = False
    hf_model_name: str = "xlm-roberta-base"
    hf_api_token: str = ""

    # Security limits
    rate_limit_requests_per_minute: int = 60
    max_message_length: int = 4000
    max_url_length: int = 2048
    enable_safe_redirect_check: bool = False

    # Paths
    model_dir: Path = BACKEND_DIR / "app" / "models"
    data_dir: Path = ROOT_DIR / "data"

    @property
    def cors_origins(self) -> List[str]:
        origins = [o.strip() for o in self.allowed_origins.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]

    @property
    def supabase_configured(self) -> bool:
        def _real(v: str) -> bool:
            l = v.strip().lower()
            return bool(l) and not any(
                m in l for m in ("your-project", "your-supabase", "your-anon-key", "placeholder")
            )
        return _real(self.supabase_url) and _real(self.supabase_anon_key)

    @property
    def safe_browsing_configured(self) -> bool:
        return bool(self.google_safe_browsing_api_key.strip())

    @property
    def llm_configured(self) -> bool:
        return bool(self.llm_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
