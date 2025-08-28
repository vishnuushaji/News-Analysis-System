"""
Configuration management for the news analysis system
"""
from typing import List, Dict, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
import json
from dotenv import load_dotenv
load_dotenv()  # ✅ forces `.env` to be loaded into os.environ

class Settings(BaseSettings):
    """Application settings"""

    # === API Keys ===
    google_api_key: str = Field(..., alias="GOOGLE_API_KEY")

    # === Database Configuration ===
    mongodb_url: Optional[str] = Field(None, alias="MONGODB_URL")
    mongodb_database: Optional[str] = Field(None, alias="MONGODB_DATABASE")
    redis_url: Optional[str] = Field(None, alias="REDIS_URL")

    # === LLM Config ===
    llm_model: str = Field("gemini-2.5-flash", alias="LLM_MODEL")
    max_tokens: int = 1000
    temperature: float = 0.1

    # === Scraping Defaults ===
    default_sources: List[str] = Field(
        default=[
            "https://www.reuters.com/world/",
            "https://www.bbc.com/news",
            "https://apnews.com/",
            "https://www.cnn.com/world",
        ],
        alias="DEFAULT_SOURCES",
    )

    scraper_concurrent_limit: int = Field(5, alias="SCRAPER_CONCURRENT_LIMIT")
    scraper_request_timeout: int = Field(30, alias="SCRAPER_REQUEST_TIMEOUT")

    # === Risk Scoring ===
    risk_threshold_high: float = Field(0.7, alias="RISK_THRESHOLD_HIGH")
    risk_threshold_medium: float = Field(0.4, alias="RISK_THRESHOLD_MEDIUM")

    # === Scraper Settings ===
    enable_proxy_rotation: bool = Field(False, alias="ENABLE_PROXY_ROTATION")
    proxy_list: Optional[str] = Field(None, alias="PROXY_LIST")
    user_agent_rotation: bool = Field(True, alias="USER_AGENT_ROTATION")
    captcha_solving: bool = Field(False, alias="CAPTCHA_SOLVING")

    # === Performance Settings ===
    max_workers: int = Field(3, alias="MAX_WORKERS")
    task_queue_max_size: int = Field(100, alias="TASK_QUEUE_MAX_SIZE")
    analysis_batch_size: int = Field(5, alias="ANALYSIS_BATCH_SIZE")

    # === File storage defaults ===
    data_directory: str = "data"
    news_file: str = "news_articles.json"
    analysis_file: str = "analysis_results.json"

    # === Risk thresholds in dict form (derived) ===
    @property
    def risk_thresholds(self) -> Dict[str, float]:
        return {
            "medium": self.risk_threshold_medium,
            "high": self.risk_threshold_high,
        }

    # === Field Validators ===
    @field_validator("default_sources", mode="before")
    def parse_sources(cls, v):
        """Allow JSON arrays or comma-separated strings in DEFAULT_SOURCES"""
        if isinstance(v, str):
            try:
                return json.loads(v)  # valid JSON list
            except Exception:
                return [s.strip() for s in v.split(",")]
        return v

    # === Config ===
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", case_sensitive=False
    )


# Global settings instance
settings = Settings()


def get_prompt_template(template_name: str) -> str:
    """Load prompt template from file"""
    try:
        with open(f"templates/{template_name}.txt", "r", encoding="utf-8") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def update_llm_settings(
    model: str = None, temperature: float = None, max_tokens: int = None
):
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
    if score <= settings.risk_threshold_medium:
        return "low"
    elif score <= settings.risk_threshold_high:
        return "medium"
    elif score <= 1:
        return "high"
    else:
        return "critical"