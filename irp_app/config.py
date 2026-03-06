from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # Database
    DATABASE_URL: str = "sqlite:///data/irp.db"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: list[str] = ["http://localhost:8501"]

    # Anthropic (required only for admin LLM features)
    ANTHROPIC_API_KEY: str = ""

    # Admin features
    ADMIN_ENABLED: bool = True


settings = Settings()
