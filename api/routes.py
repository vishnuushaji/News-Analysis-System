"""
FastAPI routes for the news analysis system
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from typing import List, Optional
from datetime import datetime
import logging
from models.news_models import (
    ScrapingTask, AnalysisResult, NewsArticle, ScrapeRequest,
    AnalysisQuery, LLMConfig, RiskLevel, TaskStatus
)
from services.task_queue import task_queue
from services.storage_service import storage_service
from services.llm_service import llm_service
from config import settings, update_llm_settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Task Management Endpoints

@router.post("/scrape", response_model=dict)
async def trigger_scraping(request: ScrapeRequest):
    """Trigger news scraping from specified sources"""
    try:
        sources = request.sources or settings.default_sources
        
        # Update LLM config if provided
        if request.llm_config:
            update_llm_settings(
                model=request.llm_config.model,
                temperature=request.llm_config.temperature,
                max_tokens=request.llm_config.max_tokens
            )
        
        # Create scraping task
        task_id = task_queue.create_scraping_task(sources, request.analyze)
        
        return {
            "message": "Scraping task created successfully",
            "task_id": task_id,
            "sources": sources,
            "analyze": request.analyze
        }
        
    except Exception as e:
        logger.error(f"Error creating scraping task: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tasks/{task_id}", response_model=ScrapingTask)
async def get_task_status(task_id: str):
    """Get the status of a scraping task"""
    task = task_queue.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return task

@router.get("/tasks", response_model=List[ScrapingTask])
async def get_all_tasks():
    """Get all scraping tasks"""
    return task_queue.get_all_tasks()

# Data Retrieval Endpoints

@router.get("/articles", response_model=List[NewsArticle])
async def get_articles(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    source: Optional[str] = Query(None)
):
    """Get scraped news articles"""
    try:
        articles = storage_service.get_articles(
            limit=limit,
            offset=offset,
            source=source
        )
        return articles
    except Exception as e:
        logger.error(f"Error retrieving articles: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/articles/{article_id}", response_model=NewsArticle)
async def get_article(article_id: str):
    """Get a specific article by ID"""
    article = storage_service.get_article_by_id(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    
    return article

@router.get("/analysis", response_model=List[AnalysisResult])
async def get_analysis_results(
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    risk_level: Optional[RiskLevel] = Query(None),
    source: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None)
):
    """Get analysis results with filtering options"""
    try:
        results = storage_service.get_analysis_results(
            limit=limit,
            offset=offset,
            risk_level=risk_level,
            source=source,
            start_date=start_date,
            end_date=end_date
        )
        return results
    except Exception as e:
        logger.error(f"Error retrieving analysis results: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/analysis/stats")
async def get_analysis_stats():
    """Get analysis statistics"""
    try:
        stats = storage_service.get_analysis_stats()
        return stats
    except Exception as e:
        logger.error(f"Error retrieving stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Configuration Endpoints

@router.post("/config/llm")
async def update_llm_config(config: LLMConfig):
    """Update LLM configuration"""
    try:
        # Update global settings
        update_llm_settings(
            model=config.model,
            temperature=config.temperature,
            max_tokens=config.max_tokens
        )
        
        # Update service config
        llm_service.update_model_config(
            model=config.model,
            temperature=config.temperature,
            max_tokens=config.max_tokens
        )
        
        return {
            "message": "LLM configuration updated successfully",
            "config": {
                "model": settings.llm_model,
                "temperature": settings.temperature,
                "max_tokens": settings.max_tokens
            }
        }
        
    except Exception as e:
        logger.error(f"Error updating LLM config: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/config/llm")
async def get_llm_config():
    """Get current LLM configuration"""
    return {
        "model": settings.llm_model,
        "temperature": settings.temperature,
        "max_tokens": settings.max_tokens,
        "available_models": ["gpt-5", "gpt-4o", "gpt-4"]
    }

@router.get("/config/sources")
async def get_default_sources():
    """Get default news sources"""
    return {
        "default_sources": settings.default_sources,
        "max_concurrent_requests": settings.max_concurrent_requests,
        "request_timeout": settings.request_timeout
    }

# Analysis Endpoints

@router.post("/analyze/{article_id}")
async def analyze_single_article(article_id: str):
    """Analyze a single article"""
    try:
        # Get article
        article = storage_service.get_article_by_id(article_id)
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")
        
        # Analyze article
        analysis = await llm_service.analyze_article(article)
        if not analysis:
            raise HTTPException(status_code=500, detail="Analysis failed")
        
        # Create and save result
        result = AnalysisResult(
            article_id=article.id,
            article=article,
            analysis=analysis,
            analyzed_at=datetime.now()
        )
        
        storage_service.save_analysis_results([result])
        
        return {
            "message": "Article analyzed successfully",
            "analysis": analysis
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing article {article_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

# Health and Status Endpoints

@router.get("/status")
async def get_system_status():
    """Get system status"""
    try:
        # Get task queue status
        pending_tasks = len(task_queue.get_pending_tasks())
        total_tasks = len(task_queue.get_all_tasks())
        
        # Get storage stats
        stats = storage_service.get_analysis_stats()
        
        return {
            "status": "healthy",
            "task_queue": {
                "running": task_queue.running,
                "pending_tasks": pending_tasks,
                "total_tasks": total_tasks
            },
            "storage": {
                "total_articles": stats.get("total_articles", 0)
            },
            "llm_config": {
                "model": settings.llm_model,
                "temperature": settings.temperature
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting system status: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
