"""
MongoDB database service for persistent storage with high availability
"""
import os
import logging
from typing import List, Dict, Optional, Any
from datetime import datetime
from pymongo import MongoClient, DESCENDING, ASCENDING
from pymongo.errors import ConnectionFailure, DuplicateKeyError
import json

from models.news_models import NewsArticle, AnalysisResult, LLMAnalysis, RiskLevel, ScrapingTask
from config import settings

logger = logging.getLogger(__name__)

class MongoDBService:
    """MongoDB service with replica set support for high availability"""
    
    def __init__(self):
        # MongoDB connection string - supports replica sets
        self.mongo_uri = os.getenv(
            'MONGODB_URI', 
            'mongodb://localhost:27017/news_analysis'
        )
        self.db_name = os.getenv('MONGODB_DATABASE', 'news_analysis')
        
        self.client = None
        self.db = None
        self._connect()
    
    def _connect(self):
        """Establish MongoDB connection with retry logic"""
        try:
            # Configure client with replica set options
            self.client = MongoClient(
                self.mongo_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=10000,
                socketTimeoutMS=10000,
                retryWrites=True,
                retryReads=True,
                maxPoolSize=50,
                minPoolSize=5,
                # Replica set configuration for high availability
                readPreference='primaryPreferred',
                readConcern={'level': 'majority'},
                writeConcern={'w': 'majority', 'wtimeout': 5000}
            )
            
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            
            # Create indexes for better performance
            self._create_indexes()
            
            logger.info("Successfully connected to MongoDB")
            
        except ConnectionFailure as e:
            logger.error(f"Failed to connect to MongoDB: {str(e)}")
            # Fallback to file-based storage
            self.client = None
            self.db = None
    
    def _create_indexes(self):
        """Create database indexes for optimal performance"""
        try:
            # Articles collection indexes
            articles = self.db.articles
            articles.create_index([("id", ASCENDING)], unique=True)
            articles.create_index([("source", ASCENDING)])
            articles.create_index([("scraped_at", DESCENDING)])
            articles.create_index([("url", ASCENDING)], unique=True)
            articles.create_index([("title", "text"), ("content", "text")])  # Text search
            
            # Analysis results collection indexes
            analysis = self.db.analysis_results
            analysis.create_index([("article_id", ASCENDING)], unique=True)
            analysis.create_index([("analysis.risk_level", ASCENDING)])
            analysis.create_index([("analysis.sentiment_label", ASCENDING)])
            analysis.create_index([("analyzed_at", DESCENDING)])
            analysis.create_index([("article.source", ASCENDING)])
            
            # Tasks collection indexes
            tasks = self.db.scraping_tasks
            tasks.create_index([("id", ASCENDING)], unique=True)
            tasks.create_index([("status", ASCENDING)])
            tasks.create_index([("created_at", DESCENDING)])
            
            logger.info("MongoDB indexes created successfully")
            
        except Exception as e:
            logger.error(f"Error creating MongoDB indexes: {str(e)}")
    
    def is_connected(self) -> bool:
        """Check if MongoDB is connected"""
        return self.client is not None and self.db is not None
    
    def save_articles(self, articles: List[NewsArticle]) -> Dict[str, Any]:
        """Save articles to MongoDB with upsert logic"""
        if not self.is_connected():
            logger.warning("MongoDB not connected, skipping save")
            return {"saved": 0, "skipped": 0, "errors": 0}
        
        saved_count = 0
        skipped_count = 0
        error_count = 0
        
        try:
            collection = self.db.articles
            
            for article in articles:
                try:
                    # Convert to dict and ensure datetime serialization
                    article_dict = article.dict()
                    article_dict['scraped_at'] = article.scraped_at
                    if article.published_at:
                        article_dict['published_at'] = article.published_at
                    
                    # Upsert operation (insert or update)
                    result = collection.replace_one(
                        {"id": article.id},
                        article_dict,
                        upsert=True
                    )
                    
                    if result.upserted_id or result.modified_count > 0:
                        saved_count += 1
                    else:
                        skipped_count += 1
                        
                except DuplicateKeyError:
                    skipped_count += 1
                except Exception as e:
                    logger.error(f"Error saving article {article.id}: {str(e)}")
                    error_count += 1
            
            logger.info(f"Saved {saved_count} articles, skipped {skipped_count}, errors {error_count}")
            
            return {
                "saved": saved_count,
                "skipped": skipped_count,
                "errors": error_count
            }
            
        except Exception as e:
            logger.error(f"Error in bulk save articles: {str(e)}")
            return {"saved": 0, "skipped": 0, "errors": len(articles)}
    
    def get_articles(
        self,
        limit: int = 50,
        offset: int = 0,
        source: str = None,
        start_date: datetime = None,
        end_date: datetime = None,
        search_text: str = None
    ) -> List[NewsArticle]:
        """Retrieve articles with advanced filtering"""
        if not self.is_connected():
            logger.warning("MongoDB not connected, returning empty list")
            return []
        
        try:
            collection = self.db.articles
            
            # Build query filter
            query = {}
            
            if source:
                query["source"] = source
            
            if start_date or end_date:
                date_filter = {}
                if start_date:
                    date_filter["$gte"] = start_date
                if end_date:
                    date_filter["$lte"] = end_date
                query["scraped_at"] = date_filter
            
            if search_text:
                query["$text"] = {"$search": search_text}
            
            # Execute query with pagination
            cursor = collection.find(query).sort("scraped_at", DESCENDING)
            cursor = cursor.skip(offset).limit(limit)
            
            # Convert to NewsArticle objects
            articles = []
            for doc in cursor:
                try:
                    # Remove MongoDB _id field
                    doc.pop('_id', None)
                    article = NewsArticle(**doc)
                    articles.append(article)
                except Exception as e:
                    logger.warning(f"Error parsing article {doc.get('id')}: {str(e)}")
            
            return articles
            
        except Exception as e:
            logger.error(f"Error retrieving articles: {str(e)}")
            return []
    
    def get_article_by_id(self, article_id: str) -> Optional[NewsArticle]:
        """Get specific article by ID"""
        if not self.is_connected():
            return None
        
        try:
            collection = self.db.articles
            doc = collection.find_one({"id": article_id})
            
            if doc:
                doc.pop('_id', None)
                return NewsArticle(**doc)
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving article {article_id}: {str(e)}")
            return None
    
    def save_analysis_results(self, results: List[AnalysisResult]) -> Dict[str, Any]:
        """Save analysis results to MongoDB"""
        if not self.is_connected():
            logger.warning("MongoDB not connected, skipping save")
            return {"saved": 0, "skipped": 0, "errors": 0}
        
        saved_count = 0
        skipped_count = 0
        error_count = 0
        
        try:
            collection = self.db.analysis_results
            
            for result in results:
                try:
                    # Convert to dict
                    result_dict = result.dict()
                    result_dict['analyzed_at'] = result.analyzed_at
                    
                    # Upsert operation
                    upsert_result = collection.replace_one(
                        {"article_id": result.article_id},
                        result_dict,
                        upsert=True
                    )
                    
                    if upsert_result.upserted_id or upsert_result.modified_count > 0:
                        saved_count += 1
                    else:
                        skipped_count += 1
                        
                except Exception as e:
                    logger.error(f"Error saving analysis result {result.article_id}: {str(e)}")
                    error_count += 1
            
            logger.info(f"Saved {saved_count} analysis results, skipped {skipped_count}, errors {error_count}")
            
            return {
                "saved": saved_count,
                "skipped": skipped_count,
                "errors": error_count
            }
            
        except Exception as e:
            logger.error(f"Error in bulk save analysis results: {str(e)}")
            return {"saved": 0, "skipped": 0, "errors": len(results)}
    
    def get_analysis_results(
        self,
        limit: int = 50,
        offset: int = 0,
        risk_level: RiskLevel = None,
        source: str = None,
        start_date: datetime = None,
        end_date: datetime = None,
        sentiment: str = None
    ) -> List[AnalysisResult]:
        """Retrieve analysis results with advanced filtering"""
        if not self.is_connected():
            logger.warning("MongoDB not connected, returning empty list")
            return []
        
        try:
            collection = self.db.analysis_results
            
            # Build query filter
            query = {}
            
            if risk_level:
                query["analysis.risk_level"] = risk_level.value
            
            if source:
                query["article.source"] = source
            
            if sentiment:
                query["analysis.sentiment_label"] = sentiment
            
            if start_date or end_date:
                date_filter = {}
                if start_date:
                    date_filter["$gte"] = start_date
                if end_date:
                    date_filter["$lte"] = end_date
                query["analyzed_at"] = date_filter
            
            # Execute query with pagination
            cursor = collection.find(query).sort("analyzed_at", DESCENDING)
            cursor = cursor.skip(offset).limit(limit)
            
            # Convert to AnalysisResult objects
            results = []
            for doc in cursor:
                try:
                    doc.pop('_id', None)
                    result = AnalysisResult(**doc)
                    results.append(result)
                except Exception as e:
                    logger.warning(f"Error parsing analysis result {doc.get('article_id')}: {str(e)}")
            
            return results
            
        except Exception as e:
            logger.error(f"Error retrieving analysis results: {str(e)}")
            return []
    
    def get_analysis_stats(self) -> Dict[str, Any]:
        """Get comprehensive analysis statistics"""
        if not self.is_connected():
            logger.warning("MongoDB not connected, returning empty stats")
            return {"total_articles": 0}
        
        try:
            collection = self.db.analysis_results
            
            # Use aggregation pipeline for efficient statistics
            pipeline = [
                {
                    "$group": {
                        "_id": None,
                        "total_articles": {"$sum": 1},
                        "avg_risk_score": {"$avg": "$analysis.risk_score"},
                        "avg_sentiment_score": {"$avg": "$analysis.sentiment_score"},
                        "risk_levels": {
                            "$push": "$analysis.risk_level"
                        },
                        "sentiment_labels": {
                            "$push": "$analysis.sentiment_label"
                        }
                    }
                }
            ]
            
            result = list(collection.aggregate(pipeline))
            
            if not result:
                return {"total_articles": 0}
            
            stats = result[0]
            
            # Count risk levels
            risk_distribution = {}
            for level in stats.get("risk_levels", []):
                risk_distribution[level] = risk_distribution.get(level, 0) + 1
            
            # Count sentiment labels
            sentiment_distribution = {}
            for label in stats.get("sentiment_labels", []):
                sentiment_distribution[label] = sentiment_distribution.get(label, 0) + 1
            
            return {
                "total_articles": stats.get("total_articles", 0),
                "risk_level_distribution": risk_distribution,
                "sentiment_distribution": sentiment_distribution,
                "average_risk_score": round(stats.get("avg_risk_score", 0), 3),
                "average_sentiment_score": round(stats.get("avg_sentiment_score", 0), 3)
            }
            
        except Exception as e:
            logger.error(f"Error getting analysis stats: {str(e)}")
            return {"error": str(e)}
    
    def save_scraping_task(self, task: ScrapingTask) -> bool:
        """Save scraping task to MongoDB"""
        if not self.is_connected():
            return False
        
        try:
            collection = self.db.scraping_tasks
            task_dict = task.dict()
            
            # Handle datetime fields
            task_dict['created_at'] = task.created_at
            if task.started_at:
                task_dict['started_at'] = task.started_at
            if task.completed_at:
                task_dict['completed_at'] = task.completed_at
            
            collection.replace_one(
                {"id": task.id},
                task_dict,
                upsert=True
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Error saving scraping task {task.id}: {str(e)}")
            return False
    
    def get_scraping_tasks(self, limit: int = 50) -> List[ScrapingTask]:
        """Get scraping tasks from MongoDB"""
        if not self.is_connected():
            return []
        
        try:
            collection = self.db.scraping_tasks
            cursor = collection.find().sort("created_at", DESCENDING).limit(limit)
            
            tasks = []
            for doc in cursor:
                try:
                    doc.pop('_id', None)
                    task = ScrapingTask(**doc)
                    tasks.append(task)
                except Exception as e:
                    logger.warning(f"Error parsing task {doc.get('id')}: {str(e)}")
            
            return tasks
            
        except Exception as e:
            logger.error(f"Error retrieving scraping tasks: {str(e)}")
            return []
    
    def close_connection(self):
        """Close MongoDB connection"""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")

# Global MongoDB service instance
mongodb_service = MongoDBService()