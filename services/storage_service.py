"""
JSON file-based storage service for news articles and analysis results
"""
import json
import os
from typing import List, Dict, Optional, Any
from datetime import datetime
import logging
from models.news_models import NewsArticle, AnalysisResult, LLMAnalysis, RiskLevel
from config import settings

logger = logging.getLogger(__name__)

class StorageService:
    """File-based storage service"""
    
    def __init__(self):
        # Ensure data directory exists
        os.makedirs(settings.data_directory, exist_ok=True)
        self.news_file_path = os.path.join(settings.data_directory, settings.news_file)
        self.analysis_file_path = os.path.join(settings.data_directory, settings.analysis_file)
    
    def _read_json_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Read JSON file and return data"""
        try:
            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return []
        except Exception as e:
            logger.error(f"Error reading {file_path}: {str(e)}")
            return []
    
    def _write_json_file(self, file_path: str, data: List[Dict[str, Any]]):
        """Write data to JSON file"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        except Exception as e:
            logger.error(f"Error writing {file_path}: {str(e)}")
            raise
    
    def save_articles(self, articles: List[NewsArticle]):
        """Save news articles to storage"""
        try:
            # Read existing articles
            existing_data = self._read_json_file(self.news_file_path)
            existing_ids = {item.get('id') for item in existing_data}
            
            # Add new articles
            new_articles = []
            for article in articles:
                if article.id not in existing_ids:
                    new_articles.append(article.dict())
            
            if new_articles:
                existing_data.extend(new_articles)
                self._write_json_file(self.news_file_path, existing_data)
                logger.info(f"Saved {len(new_articles)} new articles")
            
        except Exception as e:
            logger.error(f"Error saving articles: {str(e)}")
            raise
    
    def get_articles(self, limit: int = 50, offset: int = 0, source: str = None) -> List[NewsArticle]:
        """Retrieve news articles from storage"""
        try:
            data = self._read_json_file(self.news_file_path)
            
            # Filter by source if specified
            if source:
                data = [item for item in data if item.get('source') == source]
            
            # Sort by scraped_at descending
            data.sort(key=lambda x: x.get('scraped_at', ''), reverse=True)
            
            # Apply pagination
            paginated_data = data[offset:offset + limit]
            
            # Convert to NewsArticle objects
            articles = []
            for item in paginated_data:
                try:
                    article = NewsArticle(**item)
                    articles.append(article)
                except Exception as e:
                    logger.warning(f"Error parsing article {item.get('id')}: {str(e)}")
            
            return articles
            
        except Exception as e:
            logger.error(f"Error retrieving articles: {str(e)}")
            return []
    
    def get_article_by_id(self, article_id: str) -> Optional[NewsArticle]:
        """Get a specific article by ID"""
        try:
            data = self._read_json_file(self.news_file_path)
            for item in data:
                if item.get('id') == article_id:
                    return NewsArticle(**item)
            return None
        except Exception as e:
            logger.error(f"Error retrieving article {article_id}: {str(e)}")
            return None
    
    def save_analysis_results(self, results: List[AnalysisResult]):
        """Save analysis results to storage"""
        try:
            # Read existing results
            existing_data = self._read_json_file(self.analysis_file_path)
            existing_ids = {item.get('article_id') for item in existing_data}
            
            # Add new results
            new_results = []
            for result in results:
                if result.article_id not in existing_ids:
                    new_results.append(result.dict())
            
            if new_results:
                existing_data.extend(new_results)
                self._write_json_file(self.analysis_file_path, existing_data)
                logger.info(f"Saved {len(new_results)} new analysis results")
            
        except Exception as e:
            logger.error(f"Error saving analysis results: {str(e)}")
            raise
    
    def get_analysis_results(
        self,
        limit: int = 50,
        offset: int = 0,
        risk_level: RiskLevel = None,
        source: str = None,
        start_date: datetime = None,
        end_date: datetime = None
    ) -> List[AnalysisResult]:
        """Retrieve analysis results with filtering"""
        try:
            data = self._read_json_file(self.analysis_file_path)
            
            # Apply filters
            if risk_level:
                data = [item for item in data if item.get('analysis', {}).get('risk_level') == risk_level.value]
            
            if source:
                data = [item for item in data if item.get('article', {}).get('source') == source]
            
            if start_date:
                data = [item for item in data if item.get('analyzed_at', '') >= start_date.isoformat()]
            
            if end_date:
                data = [item for item in data if item.get('analyzed_at', '') <= end_date.isoformat()]
            
            # Sort by analyzed_at descending
            data.sort(key=lambda x: x.get('analyzed_at', ''), reverse=True)
            
            # Apply pagination
            paginated_data = data[offset:offset + limit]
            
            # Convert to AnalysisResult objects
            results = []
            for item in paginated_data:
                try:
                    result = AnalysisResult(**item)
                    results.append(result)
                except Exception as e:
                    logger.warning(f"Error parsing analysis result {item.get('article_id')}: {str(e)}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving analysis results: {str(e)}")
            return []
    
    def get_analysis_stats(self) -> Dict[str, Any]:
        """Get analysis statistics"""
        try:
            data = self._read_json_file(self.analysis_file_path)
            
            total_articles = len(data)
            if total_articles == 0:
                return {"total_articles": 0}
            
            # Risk level distribution
            risk_levels = {}
            sentiment_distribution = {"positive": 0, "negative": 0, "neutral": 0}
            
            for item in data:
                analysis = item.get('analysis', {})
                risk_level = analysis.get('risk_level', 'unknown')
                sentiment = analysis.get('sentiment_label', 'unknown')
                
                risk_levels[risk_level] = risk_levels.get(risk_level, 0) + 1
                if sentiment in sentiment_distribution:
                    sentiment_distribution[sentiment] += 1
            
            # Calculate average scores
            risk_scores = [item.get('analysis', {}).get('risk_score', 0) for item in data]
            sentiment_scores = [item.get('analysis', {}).get('sentiment_score', 0) for item in data]
            
            avg_risk_score = sum(risk_scores) / len(risk_scores) if risk_scores else 0
            avg_sentiment_score = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
            
            return {
                "total_articles": total_articles,
                "risk_level_distribution": risk_levels,
                "sentiment_distribution": sentiment_distribution,
                "average_risk_score": round(avg_risk_score, 3),
                "average_sentiment_score": round(avg_sentiment_score, 3)
            }
            
        except Exception as e:
            logger.error(f"Error getting analysis stats: {str(e)}")
            return {"error": str(e)}

# Global storage service instance
storage_service = StorageService()
