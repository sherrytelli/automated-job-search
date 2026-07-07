from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "AI Job Discovery Agent"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://jobsearch:jobsearch@localhost:5432/jobsearch"
    DATABASE_URL_SYNC: str = "postgresql://jobsearch:jobsearch@localhost:5432/jobsearch"

    # JWT
    JWT_SECRET_KEY: str = "CHANGE-ME-IN-PRODUCTION"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # LLM
    GOOGLE_API_KEY: str = ""

    # RapidAPI (JSearch)
    RAPIDAPI_KEY: str = ""

    # Location filter
    DEFAULT_SEARCH_LOCATION: str = "Karachi and Lahore, Pakistan"
    ALLOWED_LOCATIONS: list[str] = ["Karachi", "Lahore", "Pakistan"]

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
