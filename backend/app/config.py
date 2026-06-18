from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Read from .env file (automatically searched in the current working directory)
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    GROQ_API_KEY: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    DATABASE_URL: str = ""
    SUPABASE_DB_URL: str = ""
    HUGGING_FACE_API: str = ""
    ENV: str = "development"

settings = Settings()
