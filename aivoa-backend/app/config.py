from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/aivoa_complaints"
    groq_api_key: str = "" #qrok api key here
    groq_model_fast: str = "llama-3.1-8b-instant"
    groq_model_strong: str = "llama-3.1-8b-instant"
    cors_origins: str = "http://localhost:5173"

    class Config:
        env_file = ".env"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
