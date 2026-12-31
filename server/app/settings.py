"""Environment and Streamlit configuration for inquiry-only MedGuardAI V2."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = SERVER_DIR / ".env"


class Settings(BaseSettings):
    fastrouter_api_key: str = ""
    fastrouter_base_url: str = "https://api.fastrouter.ai/api/v1"
    fastrouter_model: str = ""
    web_search_max_results: int = 6
    openfda_api_key: str = ""
    pubmed_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
