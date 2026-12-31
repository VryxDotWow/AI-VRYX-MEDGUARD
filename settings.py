"""Local PostgreSQL configuration for MedGuardAI V2."""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

SERVER_DIR = Path(__file__).resolve().parents[1]
ENV_FILE = SERVER_DIR / ".env"

class Settings(BaseSettings):
    # Empty by default: the app must not silently connect using a dummy password.
    database_url: str = ""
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

class Base(DeclarativeBase):
    pass


def _build_engine():
    url = settings.database_url.strip()
    if not url:
        return None
    if not (url.startswith("postgresql://") or url.startswith("postgresql+psycopg://")):
        raise ValueError("DATABASE_URL must use PostgreSQL (postgresql+psycopg://...).")
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_recycle=1800,
        connect_args={"connect_timeout": 5},
    )

engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False) if engine else None


def check_database_connection() -> tuple[bool, str]:
    """Check the local PostgreSQL connection without exposing credentials."""
    if engine is None:
        return False, "DATABASE_URL is not configured in server/.env."
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True, "PostgreSQL connection successful."
    except Exception as exc:
        return False, f"PostgreSQL connection failed: {type(exc).__name__}: {str(exc)[:180]}"
