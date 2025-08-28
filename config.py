"""
Configuration management for the news analysis system
"""
import os
from typing import List, Dict, Any
from pydantic_settings import BaseSettings
import json

class Settings(BaseSettings):
    """Application settings"""
    
    # API Keys
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    
    # LLM Settings
    llm_model: str = "gemini-2.5-flash"  # the newest Gemini model
    max_tokens: int = 1000
    temperature: float = 0.1
    
    # Scraping Settings
    max_concurrent_requests: int = 5
    request_timeout: int = 30
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    
    # Storage Settings
    data_directory: str = "data"
    news_file: str = "news_articles.json"
    analysis_file: str = "analysis_results.json"
    
    # Risk Scoring Settings
    risk_thresholds: Dict[str, float] = {
        "low": 0.3,
        "medium": 0.6,
        "high": 0.8
    }
    
    # Default News Sources
    default_sources: List[str] = [
        "https://www.reuters.com/world/",
        "https://www.bbc.com/news",
        "https://apnews.com/",
        "https://www.cnn.com/world"
    ]

    class Config:
        env_file = ".env"

# Global settings instance
settings = Settings()

def get_prompt_template(template_name: str) -> str:
    """Load prompt template from file"""
    try:
        with open(f"templates/{template_name}.txt", "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""

def update_llm_settings(model: str = None, temperature: float = None, max_tokens: int = None):
    """Update LLM settings at runtime"""
    global settings
    if model:
        settings.llm_model = model
    if temperature is not None:
        settings.temperature = temperature
    if max_tokens:
        settings.max_tokens = max_tokens

def get_risk_level(score: float) -> str:
    """Convert risk score to risk level"""
    if score <= settings.risk_thresholds["low"]:
        return "low"
    elif score <= settings.risk_thresholds["medium"]:
        return "medium"
    elif score <= settings.risk_thresholds["high"]:
        return "high"
    else:
        return "critical"
