"""
Simple in-memory task queue for processing news scraping and analysis
"""
import asyncio
import uuid
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
import logging
from models.news_models import ScrapingTask, TaskStatus, NewsArticle, AnalysisResult
from services.scraper_service import scrape_news_sources
from services.llm_service import llm_service
from services.storage_service import storage_service

logger = logging.getLogger(__name__)

class TaskQueue:
    """Simple in-memory task queue"""
    
    def __init__(self):
        self.tasks: Dict[str, ScrapingTask] = {}
        self.running = False
        self.worker_task = None
    
    def start(self):
        """Start the task queue worker"""
        if not self.running:
            self.running = True
            self.worker_task = asyncio.create_task(self._worker())
            logger.info("Task queue started")
    
    def stop(self):
        """Stop the task queue worker"""
        self.running = False
        if self.worker_task:
            self.worker_task.cancel()
            logger.info("Task queue stopped")
    
    def create_scraping_task(self, sources: List[str], analyze: bool = True) -> str:
        """Create a new scraping task"""
        task_id = str(uuid.uuid4())
        task = ScrapingTask(
            id=task_id,
            sources=sources,
            status=TaskStatus.PENDING,
            created_at=datetime.now()
        )
        
        self.tasks[task_id] = task
        logger.info(f"Created scraping task {task_id} for {len(sources)} sources")
        return task_id
    
    def get_task(self, task_id: str) -> Optional[ScrapingTask]:
        """Get task by ID"""
        return self.tasks.get(task_id)
    
    def get_all_tasks(self) -> List[ScrapingTask]:
        """Get all tasks"""
        return list(self.tasks.values())
    
    def get_pending_tasks(self) -> List[ScrapingTask]:
        """Get pending tasks"""
        return [task for task in self.tasks.values() if task.status == TaskStatus.PENDING]
    
    async def _worker(self):
        """Task queue worker"""
        while self.running:
            try:
                # Get pending tasks
                pending_tasks = self.get_pending_tasks()
                
                if pending_tasks:
                    # Process the oldest pending task
                    task = min(pending_tasks, key=lambda t: t.created_at)
                    await self._process_task(task)
                else:
                    # No pending tasks, wait a bit
                    await asyncio.sleep(5)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in task queue worker: {str(e)}")
                await asyncio.sleep(10)
    
    async def _process_task(self, task: ScrapingTask):
        """Process a scraping task"""
        try:
            logger.info(f"Processing task {task.id}")
            
            # Update task status
            task.status = TaskStatus.PROCESSING
            task.started_at = datetime.now()
            task.progress = 10
            
            # Scrape articles
            logger.info(f"Scraping {len(task.sources)} sources...")
            articles = await scrape_news_sources(task.sources)
            
            task.articles_scraped = len(articles)
            task.progress = 50
            
            if articles:
                # Save articles to storage
                storage_service.save_articles(articles)
                logger.info(f"Saved {len(articles)} articles")
                
                # Analyze articles
                logger.info(f"Analyzing {len(articles)} articles...")
                analysis_results = await llm_service.batch_analyze_articles(articles)
                
                task.articles_analyzed = len(analysis_results)
                task.progress = 80
                
                # Create analysis result objects and save
                if analysis_results:
                    results = []
                    for article in articles:
                        if article.id in analysis_results:
                            result = AnalysisResult(
                                article_id=article.id,
                                article=article,
                                analysis=analysis_results[article.id],
                                analyzed_at=datetime.now()
                            )
                            results.append(result)
                    
                    storage_service.save_analysis_results(results)
                    logger.info(f"Saved {len(results)} analysis results")
            
            # Mark task as completed
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            task.progress = 100
            
            logger.info(f"Task {task.id} completed successfully")
            
        except Exception as e:
            logger.error(f"Error processing task {task.id}: {str(e)}")
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.now()
    
    async def wait_for_task(self, task_id: str, timeout: int = 300) -> ScrapingTask:
        """Wait for a task to complete"""
        start_time = datetime.now()
        
        while (datetime.now() - start_time).seconds < timeout:
            task = self.get_task(task_id)
            if task and task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                return task
            await asyncio.sleep(2)
        
        # Timeout
        task = self.get_task(task_id)
        if task:
            task.status = TaskStatus.FAILED
            task.error_message = "Task timeout"
        
        return task

# Global task queue instance
task_queue = TaskQueue()

# Start the task queue when module is imported
def start_task_queue():
    """Start the task queue"""
    if not task_queue.running:
        task_queue.start()

# Task queue will be started when the FastAPI app starts
