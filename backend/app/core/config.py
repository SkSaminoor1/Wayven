from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "WayVen - India Road Trip Planner"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Environment & Mock settings
    MOCK_MODE: bool = True
    USE_LIVE_PROVIDERS: bool = False
    
    # Optional Live APIs (Disabled by default, zero spend guaranteed)
    GOOGLE_MAPS_API_KEY: Optional[str] = None
    GOOGLE_ROUTES_API_KEY: Optional[str] = None
    
    # Database URL: Defaults to local SQLite async for zero friction; accepts Postgres in prod
    DATABASE_URL: str = "sqlite+aiosqlite:///./wayven.db"
    
    # CORS restricted to the local frontend origin
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # Fuel Pricing Defaults for India (INR per Litre / kWh)
    PETROL_PRICE_INR: float = 104.50
    DIESEL_PRICE_INR: float = 92.50
    EV_PER_KWH_INR: float = 18.00
    
    # AI Foundation Settings
    AI_ENABLED: bool = False
    AI_PROVIDER: str = "mock"  # "mock", "openai", "gemini"
    AI_MODEL: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    GEMINI_API_KEY: Optional[str] = None
    AI_MAX_INPUT_TOKENS: int = 4000
    AI_MAX_OUTPUT_TOKENS: int = 800
    AI_TIMEOUT_SECONDS: float = 30.0

    # AI Conversation Management Settings
    AI_RECENT_MESSAGES_WINDOW: int = 6
    AI_SUMMARY_TRIGGER_THRESHOLD: int = 10
    AI_CONVERSATION_TTL_DAYS: int = 30
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )


settings = Settings()

