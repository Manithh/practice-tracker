from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    secret_key: str
    token_minutes: int = 60

    @property
    def sqlalchemy_url(self) -> str:
        # Neon and others give "postgresql://"; point SQLAlchemy at psycopg 3
        return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)


settings = Settings()
