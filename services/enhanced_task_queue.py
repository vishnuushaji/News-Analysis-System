"""
Enhanced task queue with Redis queue and MongoDB persistence for high availability
"""
import asyncio
import uuid
import logging
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
from enum import Enum

from models.news_models import ScrapingTask, TaskStatus, NewsArticle, AnalysisResult
from services.advanced_scraper_service import scrape_news_sources_advanced
from services.llm_service import llm_service
from services.mongodb_service import get_mongodb_service
from services.redis_service import redis_service
from config import settings

logger = logging.getLogger(__name__)

class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    NORMAL = 5
    HIGH = 8
    URGENT = 10

class EnhancedTaskQueue:
    """Enhanced task queue with Redis and MongoDB integration"""
    
    def __init__(self):
        self.tasks: Dict[str, ScrapingTask] = {}
        self.running = False
        self.worker_tasks = []
        self.max_workers = 3  # Number of concurrent workers
        
        # Queue names for Redis
        self.pending_queue = "pending_tasks"
        self.processing_queue = "processing_tasks"
        self.failed_queue = "failed_tasks"
        
        # Initialize from persistent storage on startup
        self._load_tasks_from_storage()
    
    def _load_tasks_from_storage(self):
        """Load existing tasks from MongoDB on startup"""
        try:
            mongodb_service = get_mongodb_service()
            if mongodb_service and mongodb_service.is_connected():
                stored_tasks = mongodb_service.get_scraping_tasks(limit=100)
                for task in stored_tasks:
                    self.tasks[task.id] = task
                    
                    # Re-queue pending and processing tasks
                    if task.status == TaskStatus.PENDING:
                        self._queue_task(task.id, TaskPriority.NORMAL)
                    elif task.status == TaskStatus.PROCESSING:
                        # Reset processing tasks to pending on restart
                        task.status = TaskStatus.PENDING
                        self._queue_task(task.id, TaskPriority.HIGH)
                        self._save_task_to_storage(task)
                
                logger.info(f"Loaded {len(stored_tasks)} tasks from storage")
        except Exception as e:
            logger.error(f"Error loading tasks from storage: {str(e)}")
    
    def _queue_task(self, task_id: str, priority: TaskPriority = TaskPriority.NORMAL):
        """Add task to Redis priority queue"""
        if redis_service.is_connected():
            task_data = {"task_id": task_id, "queued_at": datetime.now().isoformat()}
            redis_service.priority_queue_push(self.pending_queue, task_data, priority.value)
        else:
            logger.warning(f"Redis not available, task {task_id} will be processed in-memory")
    
    def _save_task_to_storage(self, task: ScrapingTask):
        """Save task to both MongoDB and Redis"""
        try:
            # Save to MongoDB for persistence
            mongodb_service = get_mongodb_service()
            if mongodb_service and mongodb_service.is_connected():
                mongodb_service.save_scraping_task(task)
            
            # Cache in Redis for fast access
            if redis_service.is_connected():
                redis_service.save_task_status(task)
            
        except Exception as e:
            logger.error(f"Error saving task {task.id} to storage: {str(e)}")
    
    def _publish_task_update(self, task: ScrapingTask):
        """Publish task update for real-time notifications"""
        if redis_service.is_connected():
            update_data = {
                "task_id": task.id,
                "status": task.status.value,
                "progress": task.progress,
                "articles_scraped": task.articles_scraped,
                "articles_analyzed": task.articles_analyzed,
                "updated_at": datetime.now().isoformat()
            }
            redis_service.publish_task_update(task.id, update_data)
    
    def start(self):
        """Start the enhanced task queue with multiple workers"""
        if not self.running:
            self.running = True
            
            # Start multiple worker tasks for parallel processing
            for i in range(self.max_workers):
                worker_task = asyncio.create_task(self._worker(f"worker_{i}"))
                self.worker_tasks.append(worker_task)
            
            logger.info(f"Enhanced task queue started with {self.max_workers} workers")
    
    def stop(self):
        """Stop the task queue and all workers"""
        self.running = False
        
        # Cancel all worker tasks
        for worker_task in self.worker_tasks:
            if not worker_task.done():
                worker_task.cancel()
        
        self.worker_tasks.clear()
        logger.info("Enhanced task queue stopped")
    
    def create_scraping_task(
        self,
        sources: List[str],
        analyze: bool = True,
        priority: TaskPriority = TaskPriority.NORMAL,
        use_advanced_scraper: bool = True,
        proxy_list: List[str] = None
    ) -> str:
        """Create a new scraping task with enhanced options"""
        task_id = str(uuid.uuid4())
        task = ScrapingTask(
            id=task_id,
            sources=sources,
            status=TaskStatus.PENDING,
            created_at=datetime.now()
        )
        
        # Store additional task metadata
        task_metadata = {
            "analyze": analyze,
            "use_advanced_scraper": use_advanced_scraper,
            "proxy_list": proxy_list or []
        }
        
        self.tasks[task_id] = task
        
        # Save to storage
        self._save_task_to_storage(task)
        
        # Cache metadata separately
        if redis_service.is_connected():
            redis_service.cache_set(f"task_metadata:{task_id}", task_metadata, ttl=86400)
        
        # Queue for processing
        self._queue_task(task_id, priority)
        
        logger.info(f"Created enhanced scraping task {task_id} for {len(sources)} sources with priority {priority.name}")
        return task_id
    
    def get_task(self, task_id: str) -> Optional[ScrapingTask]:
        """Get task by ID with cache fallback"""
        # Check in-memory first
        if task_id in self.tasks:
            return self.tasks[task_id]
        
        # Check Redis cache
        if redis_service.is_connected():
            cached_task = redis_service.get_task_status(task_id)
            if cached_task:
                try:
                    task = ScrapingTask(**cached_task)
                    self.tasks[task_id] = task
                    return task
                except Exception as e:
                    logger.error(f"Error parsing cached task {task_id}: {str(e)}")
        
        # Check MongoDB
        mongodb_service = get_mongodb_service()
        if mongodb_service and mongodb_service.is_connected():
            stored_tasks = mongodb_service.get_scraping_tasks(limit=1)
            for task in stored_tasks:
                if task.id == task_id:
                    self.tasks[task_id] = task
                    return task
        
        return None
    
    def get_all_tasks(self) -> List[ScrapingTask]:
        """Get all tasks with storage fallback"""
        # Combine in-memory and stored tasks
        all_tasks = list(self.tasks.values())
        
        # Add tasks from MongoDB that might not be in memory
        mongodb_service = get_mongodb_service()
        if mongodb_service and mongodb_service.is_connected():
            stored_tasks = mongodb_service.get_scraping_tasks(limit=100)
            stored_task_ids = {task.id for task in stored_tasks}
            memory_task_ids = {task.id for task in all_tasks}
            
            # Add missing tasks from storage
            for task in stored_tasks:
                if task.id not in memory_task_ids:
                    all_tasks.append(task)
                    self.tasks[task.id] = task
        
        return sorted(all_tasks, key=lambda t: t.created_at, reverse=True)
    
    def get_pending_tasks(self) -> List[ScrapingTask]:
        """Get pending tasks"""
        return [task for task in self.tasks.values() if task.status == TaskStatus.PENDING]
    
    async def _worker(self, worker_name: str):
        """Enhanced worker with Redis queue processing"""
        logger.info(f"Started {worker_name}")
        
        while self.running:
            try:
                # Try to get task from Redis queue first
                task_data = None
                if redis_service.is_connected():
                    task_data = redis_service.priority_queue_pop(self.pending_queue)
                
                if task_data:
                    task_id = task_data.get("task_id")
                    if task_id:
                        task = self.get_task(task_id)
                        if task and task.status == TaskStatus.PENDING:
                            await self._process_task_enhanced(task, worker_name)
                        else:
                            logger.warning(f"{worker_name}: Task {task_id} not found or not pending")
                else:
                    # Fallback to in-memory processing
                    pending_tasks = self.get_pending_tasks()
                    if pending_tasks:
                        # Process oldest pending task
                        task = min(pending_tasks, key=lambda t: t.created_at)
                        await self._process_task_enhanced(task, worker_name)
                    else:
                        # No tasks available, wait
                        await asyncio.sleep(5)
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in {worker_name}: {str(e)}")
                await asyncio.sleep(10)
        
        logger.info(f"Stopped {worker_name}")
    
    async def _process_task_enhanced(self, task: ScrapingTask, worker_name: str):
        """Process task with enhanced capabilities"""
        try:
            logger.info(f"{worker_name}: Processing task {task.id}")
            
            # Update task status
            task.status = TaskStatus.PROCESSING
            task.started_at = datetime.now()
            task.progress = 10
            
            # Save status and publish update
            self._save_task_to_storage(task)
            self._publish_task_update(task)
            
            # Get task metadata
            task_metadata = {}
            if redis_service.is_connected():
                task_metadata = redis_service.cache_get(f"task_metadata:{task.id}") or {}
            
            analyze = task_metadata.get("analyze", True)
            use_advanced_scraper = task_metadata.get("use_advanced_scraper", True)
            proxy_list = task_metadata.get("proxy_list", [])
            
            # Scrape articles
            logger.info(f"{worker_name}: Scraping {len(task.sources)} sources...")
            
            if use_advanced_scraper:
                articles = await scrape_news_sources_advanced(task.sources, proxy_list)
            else:
                # Fallback to basic scraper
                from services.scraper_service import scrape_news_sources
                articles = await scrape_news_sources(task.sources)
            
            task.articles_scraped = len(articles)
            task.progress = 50
            self._save_task_to_storage(task)
            self._publish_task_update(task)
            
            if articles:
                # Save articles to MongoDB
                mongodb_service = get_mongodb_service()
                if mongodb_service and mongodb_service.is_connected():
                    mongodb_service.save_articles(articles)
                    logger.info(f"{worker_name}: Saved {len(articles)} articles to MongoDB")
                else:
                    # Fallback to file storage
                    from services.storage_service import storage_service
                    storage_service.save_articles(articles)
                    logger.info(f"{worker_name}: Saved {len(articles)} articles to file storage")
                
                if analyze:
                    # Analyze articles
                    logger.info(f"{worker_name}: Analyzing {len(articles)} articles...")
                    analysis_results = await llm_service.batch_analyze_articles(articles)
                    
                    task.articles_analyzed = len(analysis_results)
                    task.progress = 80
                    self._save_task_to_storage(task)
                    self._publish_task_update(task)
                    
                    # Create and save analysis results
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
                        
                        # Save to MongoDB or file storage
                        mongodb_service = get_mongodb_service()
                        if mongodb_service and mongodb_service.is_connected():
                            mongodb_service.save_analysis_results(results)
                            logger.info(f"{worker_name}: Saved {len(results)} analysis results to MongoDB")
                        else:
                            from services.storage_service import storage_service
                            storage_service.save_analysis_results(results)
                            logger.info(f"{worker_name}: Saved {len(results)} analysis results to file storage")
                        
                        # Cache recent analysis for faster access
                        if redis_service.is_connected():
                            for result in results[-10:]:  # Cache last 10 results
                                redis_service.cache_set(
                                    f"analysis:{result.article_id}",
                                    result.dict(),
                                    ttl=86400
                                )
            
            # Mark task as completed
            task.status = TaskStatus.COMPLETED
            task.completed_at = datetime.now()
            task.progress = 100
            
            self._save_task_to_storage(task)
            self._publish_task_update(task)
            
            logger.info(f"{worker_name}: Task {task.id} completed successfully")
            
        except Exception as e:
            logger.error(f"{worker_name}: Error processing task {task.id}: {str(e)}")
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.now()
            
            self._save_task_to_storage(task)
            self._publish_task_update(task)
            
            # Add to failed queue for potential retry
            if redis_service.is_connected():
                redis_service.queue_push(self.failed_queue, {"task_id": task.id, "error": str(e)})
    
    async def wait_for_task(self, task_id: str, timeout: int = 300) -> ScrapingTask:
        """Wait for a task to complete with real-time updates"""
        start_time = datetime.now()
        
        # Try to subscribe to real-time updates if Redis is available
        pubsub = None
        if redis_service.is_connected():
            pubsub = redis_service.subscribe_to_task_updates(task_id)
        
        try:
            while (datetime.now() - start_time).seconds < timeout:
                task = self.get_task(task_id)
                if task and task.status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    return task
                
                # If pubsub is available, listen for updates
                if pubsub:
                    try:
                        message = pubsub.get_message(timeout=2)
                        if message and message['type'] == 'message':
                            # Real-time update received
                            continue
                    except:
                        pass
                
                await asyncio.sleep(2)
                
        finally:
            if pubsub:
                pubsub.close()
        
        # Timeout
        task = self.get_task(task_id)
        if task and task.status == TaskStatus.PROCESSING:
            task.status = TaskStatus.FAILED
            task.error_message = "Task timeout"
            self._save_task_to_storage(task)
        
        return task
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get comprehensive queue statistics"""
        stats = {
            "total_tasks": len(self.tasks),
            "pending_tasks": len(self.get_pending_tasks()),
            "active_workers": len([t for t in self.worker_tasks if not t.done()]),
            "max_workers": self.max_workers,
            "queue_running": self.running
        }
        
        # Add Redis queue stats if available
        if redis_service.is_connected():
            stats.update({
                "redis_pending_queue_size": redis_service.queue_size(self.pending_queue),
                "redis_processing_queue_size": redis_service.queue_size(self.processing_queue),
                "redis_failed_queue_size": redis_service.queue_size(self.failed_queue)
            })
        
        # Add task status distribution
        status_counts = {}
        for task in self.tasks.values():
            status = task.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        stats["task_status_distribution"] = status_counts
        
        return stats
    
    def retry_failed_tasks(self, max_retries: int = 3) -> List[str]:
        """Retry failed tasks"""
        retried_tasks = []
        
        if not redis_service.is_connected():
            return retried_tasks
        
        try:
            # Get failed tasks from Redis queue
            failed_count = redis_service.queue_size(self.failed_queue)
            
            for _ in range(min(failed_count, max_retries)):
                failed_task_data = redis_service.queue_pop(self.failed_queue, timeout=1)
                if failed_task_data:
                    task_id = failed_task_data.get("task_id")
                    if task_id:
                        task = self.get_task(task_id)
                        if task:
                            # Reset task to pending
                            task.status = TaskStatus.PENDING
                            task.error_message = None
                            task.started_at = None
                            task.completed_at = None
                            task.progress = 0
                            
                            # Re-queue with high priority
                            self._queue_task(task_id, TaskPriority.HIGH)
                            self._save_task_to_storage(task)
                            
                            retried_tasks.append(task_id)
                            logger.info(f"Retrying failed task {task_id}")
            
        except Exception as e:
            logger.error(f"Error retrying failed tasks: {str(e)}")
        
        return retried_tasks

# Global enhanced task queue instance
enhanced_task_queue = EnhancedTaskQueue()

# Auto-start function
def start_enhanced_task_queue():
    """Start the enhanced task queue"""
    if not enhanced_task_queue.running:
        enhanced_task_queue.start()

# The queue will be started when the FastAPI app starts