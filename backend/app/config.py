from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DisasterLens AI"
    app_version: str = "0.1.0-m1"
    database_url: str = "sqlite:///./disasterlens.db"
    echo_threshold: float = 0.75
    nominatim_user_agent: str = "DisasterLensAI-Hackathon/0.1 (contact: local-dev@example.com)"
    nominatim_min_interval_sec: float = 1.05
    enable_external_apis: bool = True
    enable_ml_models: bool = True
    data_dir: str = str(REPO_ROOT / "data")
    faiss_index_path: str = str(REPO_ROOT / "data" / "faiss.index")
    uploads_dir: str = str(REPO_ROOT / "data" / "uploads")
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ]


settings = Settings()
