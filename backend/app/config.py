from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    db_path: str = "geofora.db"
    countries_path: str = str(DATA_DIR / "countries.json")
    deepl_api_key: str = ""
    site_url: str = "https://geofora.andresrami.com"
    news_interval_min: int = 15  # GDELT publica una tanda cada 15 min
    enable_scheduler: bool = True
    # clasificador de temas (scripts/topics_train.py); sin él, los temas salen solo de las reglas
    topics_model_path: str = str(DATA_DIR / "topics" / "model.json.gz")
    # carpeta con la web compilada (frontend/dist); vacía en desarrollo, donde la sirve Vite
    static_dir: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
