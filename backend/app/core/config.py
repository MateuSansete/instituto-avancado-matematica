from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg://iam:iam@localhost:5432/iam"
    TEST_DATABASE_URL: str = "postgresql+psycopg://iam:iam@localhost:5432/iam_test"
    SECRET_KEY: str = "change-this-secret-key-before-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]


settings = Settings()
