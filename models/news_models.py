"""
Data models for the news analysis system
"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class TaskStatus(str, Enum):
    """Task status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class RiskLevel(str, Enum):
    """Risk level enumeration"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class NewsSource(BaseModel):
    """News source configuration"""
    name: str
    url: str
    selector: Optional[str] = None  # CSS selector for article links
    enabled: bool = True

class NewsArticle(BaseModel):
    """News article model"""
    id: str = Field(..., description="Unique identifier for the article")
    title: str
    content: str
    url: str
    source: str
    scraped_at: datetime = Field(default_factory=datetime.now)
    author: Optional[str] = None
    published_at: Optional[datetime] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class LLMAnalysis(BaseModel):
    """LLM analysis result"""
    sentiment_score: float = Field(..., ge=0, le=1, description="Sentiment score (0-1)")
    sentiment_label: str
    risk_score: float = Field(..., ge=0, le=1, description="Risk score (0-1)")
    risk_level: RiskLevel
    confidence: float = Field(..., ge=0, le=1, description="Confidence score (0-1)")
    key_topics: List[str]
    summary: str
    reasoning: str

class AnalysisResult(BaseModel):
    """Complete analysis result"""
    article_id: str
    article: NewsArticle
    analysis: LLMAnalysis
    analyzed_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class ScrapingTask(BaseModel):
    """Scraping task model"""
    id: str
    sources: List[str]
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: int = 0  # 0-100
    articles_scraped: int = 0
    articles_analyzed: int = 0
    error_message: Optional[str] = None
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }

class LLMConfig(BaseModel):
    """LLM configuration"""
    model: str = "gpt-5"
    temperature: float = Field(0.1, ge=0, le=2)
    max_tokens: int = Field(1000, gt=0)
    custom_prompts: Dict[str, str] = {}

class ScrapeRequest(BaseModel):
    """API request model for triggering scraping"""
    sources: Optional[List[str]] = None
    analyze: bool = True
    llm_config: Optional[LLMConfig] = None

class AnalysisQuery(BaseModel):
    """API request model for querying analysis results"""
    limit: int = Field(50, gt=0, le=1000)
    offset: int = Field(0, ge=0)
    risk_level: Optional[RiskLevel] = None
    source: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
