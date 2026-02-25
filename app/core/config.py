from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Geospatial Valuation System"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/mafia_scoring"
    QDRANT_URL: str = "http://localhost:6333"
    
    # Engine Configurations (Placeholders)
    # MAPBOX_API_KEY: str = ""
    # OPENAI_API_KEY: str = ""

    class Config:
        env_file = ".env"

settings = Settings()
