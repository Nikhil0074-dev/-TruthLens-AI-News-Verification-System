"""
Application configuration settings
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # App Settings
    APP_NAME: str = "TruthLens - AI News Verification"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/truthlens"
    
    # Redis Cache
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # LLM Configuration (Gemini)
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-1.5-flash"
    GEMINI_MAX_TOKENS: int = 2048
    GEMINI_TEMPERATURE: float = 0.3
    
    # Search API (Brave)
    BRAVE_API_KEY: Optional[str] = None
    BRAVE_SEARCH_COUNT: int = 10
    
    # News API
    NEWS_API_KEY: Optional[str] = None
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    ALLOWED_ORIGINS: list = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]
    
    # Trust Map - Source Credibility Scores
    TRUST_MAP: dict = {
        # Government and Official (10)
        "gov": 10,
        "who.int": 10,
        "cdc.gov": 10,
        "nih.gov": 10,
        "mayoclinic.org": 10,
        
        # Major News Agencies (9)
        "reuters.com": 9,
        "apnews.com": 9,
        "bbc.com": 9,
        "bbc.co.uk": 9,
        "npr.org": 9,
        "theguardian.com": 9,
        
        # University Research (8)
        "edu": 8,
        "nature.com": 8,
        "science.org": 8,
        "sciencedirect.com": 8,
        "pubmed.ncbi.nlm.nih.gov": 8,
        
        # Established News (7-6)
        "nytimes.com": 7,
        "washingtonpost.com": 7,
        "wsj.com": 7,
        "cnn.com": 7,
        "forbes.com": 7,
        "medium.com": 6,
        "theconversation.com": 6,
        
        # Fact Check Sites
        "snopes.com": 9,
        "politifact.com": 9,
        "factcheck.org": 9,
        "facta.news": 9,
        
        # Unknown/Blogs (3-1)
        "blogspot.com": 3,
        "wordpress.com": 3,
        "unknown": 2,
        "social media": 1,
    }
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
