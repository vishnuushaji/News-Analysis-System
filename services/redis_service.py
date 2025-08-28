"""
Redis caching and queue service for high-performance task management
"""
import os
import json
import logging
from typing import Any, Dict, List, Optional, Union
from datetime import datetime, timedelta
import pickle
import redis
from redis.exceptions import ConnectionError, TimeoutError

from models.news_models import NewsArticle, AnalysisResult, ScrapingTask, TaskStatus

logger = logging.getLogger(__name__)

class RedisService:
    """Redis service for caching and queue management"""
    
    def __init__(self):
        # Redis connection configuration
        self.redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis_host = os.getenv('REDIS_HOST', 'localhost')
        self.redis_port = int(os.getenv('REDIS_PORT', '6379'))
        self.redis_db = int(os.getenv('REDIS_DB', '0'))
        self.redis_password = os.getenv('REDIS_PASSWORD', None)
        
        # Connection pools for different use cases
        self.cache_pool = None
        self.queue_pool = None
        self.pubsub_pool = None
        
        # Cache TTL settings (in seconds)
        self.default_ttl = 3600  # 1 hour
        self.analysis_ttl = 86400  # 24 hours
        self.stats_ttl = 1800  # 30 minutes
        
        self._connect()
    
    def _connect(self):
        """Establish Redis connections with connection pooling"""
        try:
            # Create connection pools for different use cases
            self.cache_pool = redis.ConnectionPool(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db,
                password=self.redis_password,
                max_connections=20,
                socket_timeout=5,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            
            self.queue_pool = redis.ConnectionPool(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db + 1,  # Separate DB for queues
                password=self.redis_password,
                max_connections=10,
                socket_timeout=10,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            
            self.pubsub_pool = redis.ConnectionPool(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db + 2,  # Separate DB for pub/sub
                password=self.redis_password,
                max_connections=5,
                socket_timeout=30,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            
            # Test connections
            cache_client = redis.Redis(connection_pool=self.cache_pool)
            cache_client.ping()
            
            queue_client = redis.Redis(connection_pool=self.queue_pool)
            queue_client.ping()
            
            logger.info("Successfully connected to Redis")
            
        except (ConnectionError, TimeoutError) as e:
            logger.error(f"Failed to connect to Redis: {str(e)}")
            self.cache_pool = None
            self.queue_pool = None
            self.pubsub_pool = None
    
    def is_connected(self) -> bool:
        """Check if Redis is connected"""
        return all([self.cache_pool, self.queue_pool, self.pubsub_pool])
    
    def get_cache_client(self) -> Optional[redis.Redis]:
        """Get Redis cache client"""
        if self.cache_pool:
            return redis.Redis(connection_pool=self.cache_pool)
        return None
    
    def get_queue_client(self) -> Optional[redis.Redis]:
        """Get Redis queue client"""
        if self.queue_pool:
            return redis.Redis(connection_pool=self.queue_pool)
        return None
    
    def get_pubsub_client(self) -> Optional[redis.Redis]:
        """Get Redis pub/sub client"""
        if self.pubsub_pool:
            return redis.Redis(connection_pool=self.pubsub_pool)
        return None
    
    # Caching methods
    
    def cache_set(self, key: str, value: Any, ttl: int = None) -> bool:
        """Set value in cache with TTL"""
        client = self.get_cache_client()
        if not client:
            return False
        
        try:
            ttl = ttl or self.default_ttl
            
            # Serialize complex objects
            if isinstance(value, (dict, list, NewsArticle, AnalysisResult)):
                if hasattr(value, 'dict'):
                    serialized_value = json.dumps(value.dict(), default=str)
                else:
                    serialized_value = json.dumps(value, default=str)
            else:
                serialized_value = str(value)
            
            return client.setex(key, ttl, serialized_value)
            
        except Exception as e:
            logger.error(f"Error setting cache key {key}: {str(e)}")
            return False
    
    def cache_get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        client = self.get_cache_client()
        if not client:
            return None
        
        try:
            value = client.get(key)
            if value:
                # Try to deserialize JSON
                try:
                    return json.loads(value.decode('utf-8'))
                except:
                    return value.decode('utf-8')
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting cache key {key}: {str(e)}")
            return None
    
    def cache_delete(self, key: str) -> bool:
        """Delete key from cache"""
        client = self.get_cache_client()
        if not client:
            return False
        
        try:
            return bool(client.delete(key))
        except Exception as e:
            logger.error(f"Error deleting cache key {key}: {str(e)}")
            return False
    
    def cache_exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        client = self.get_cache_client()
        if not client:
            return False
        
        try:
            return bool(client.exists(key))
        except Exception as e:
            logger.error(f"Error checking cache key {key}: {str(e)}")
            return False
    
    def cache_set_hash(self, key: str, mapping: Dict[str, Any], ttl: int = None) -> bool:
        """Set hash in cache"""
        client = self.get_cache_client()
        if not client:
            return False
        
        try:
            # Serialize hash values
            serialized_mapping = {}
            for k, v in mapping.items():
                if isinstance(v, (dict, list)):
                    serialized_mapping[k] = json.dumps(v, default=str)
                else:
                    serialized_mapping[k] = str(v)
            
            result = client.hmset(key, serialized_mapping)
            
            if ttl:
                client.expire(key, ttl)
            
            return result
            
        except Exception as e:
            logger.error(f"Error setting cache hash {key}: {str(e)}")
            return False
    
    def cache_get_hash(self, key: str) -> Optional[Dict[str, Any]]:
        """Get hash from cache"""
        client = self.get_cache_client()
        if not client:
            return None
        
        try:
            hash_data = client.hgetall(key)
            if not hash_data:
                return None
            
            # Deserialize hash values
            result = {}
            for k, v in hash_data.items():
                k_str = k.decode('utf-8') if isinstance(k, bytes) else k
                v_str = v.decode('utf-8') if isinstance(v, bytes) else v
                
                try:
                    result[k_str] = json.loads(v_str)
                except:
                    result[k_str] = v_str
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting cache hash {key}: {str(e)}")
            return None
    
    # Queue methods
    
    def queue_push(self, queue_name: str, item: Any) -> bool:
        """Push item to queue (FIFO)"""
        client = self.get_queue_client()
        if not client:
            return False
        
        try:
            # Serialize item
            if hasattr(item, 'dict'):
                serialized_item = json.dumps(item.dict(), default=str)
            elif isinstance(item, (dict, list)):
                serialized_item = json.dumps(item, default=str)
            else:
                serialized_item = str(item)
            
            client.lpush(queue_name, serialized_item)
            return True
            
        except Exception as e:
            logger.error(f"Error pushing to queue {queue_name}: {str(e)}")
            return False
    
    def queue_pop(self, queue_name: str, timeout: int = 1) -> Optional[Any]:
        """Pop item from queue (blocking)"""
        client = self.get_queue_client()
        if not client:
            return None
        
        try:
            result = client.brpop(queue_name, timeout=timeout)
            if result:
                _, item = result
                try:
                    return json.loads(item.decode('utf-8'))
                except:
                    return item.decode('utf-8')
            
            return None
            
        except Exception as e:
            logger.error(f"Error popping from queue {queue_name}: {str(e)}")
            return None
    
    def queue_size(self, queue_name: str) -> int:
        """Get queue size"""
        client = self.get_queue_client()
        if not client:
            return 0
        
        try:
            return client.llen(queue_name)
        except Exception as e:
            logger.error(f"Error getting queue size {queue_name}: {str(e)}")
            return 0
    
    def queue_clear(self, queue_name: str) -> bool:
        """Clear queue"""
        client = self.get_queue_client()
        if not client:
            return False
        
        try:
            return bool(client.delete(queue_name))
        except Exception as e:
            logger.error(f"Error clearing queue {queue_name}: {str(e)}")
            return False
    
    # Priority queue methods
    
    def priority_queue_push(self, queue_name: str, item: Any, priority: float) -> bool:
        """Push item to priority queue (higher priority = lower score)"""
        client = self.get_queue_client()
        if not client:
            return False
        
        try:
            # Serialize item
            if hasattr(item, 'dict'):
                serialized_item = json.dumps(item.dict(), default=str)
            elif isinstance(item, (dict, list)):
                serialized_item = json.dumps(item, default=str)
            else:
                serialized_item = str(item)
            
            # Use negative priority so higher priority items have lower scores
            score = -priority
            client.zadd(queue_name, {serialized_item: score})
            return True
            
        except Exception as e:
            logger.error(f"Error pushing to priority queue {queue_name}: {str(e)}")
            return False
    
    def priority_queue_pop(self, queue_name: str) -> Optional[Any]:
        """Pop highest priority item from queue"""
        client = self.get_queue_client()
        if not client:
            return None
        
        try:
            # Get item with lowest score (highest priority)
            result = client.zrange(queue_name, 0, 0, withscores=True)
            if result:
                item, score = result[0]
                # Remove item from queue
                client.zrem(queue_name, item)
                
                try:
                    return json.loads(item.decode('utf-8'))
                except:
                    return item.decode('utf-8')
            
            return None
            
        except Exception as e:
            logger.error(f"Error popping from priority queue {queue_name}: {str(e)}")
            return None
    
    # Task management methods
    
    def save_task_status(self, task: ScrapingTask) -> bool:
        """Save task status to Redis"""
        try:
            key = f"task:{task.id}"
            return self.cache_set(key, task.dict(), ttl=86400)  # 24 hours
        except Exception as e:
            logger.error(f"Error saving task status {task.id}: {str(e)}")
            return False
    
    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task status from Redis"""
        try:
            key = f"task:{task_id}"
            return self.cache_get(key)
        except Exception as e:
            logger.error(f"Error getting task status {task_id}: {str(e)}")
            return None
    
    def get_active_tasks(self) -> List[str]:
        """Get list of active task IDs"""
        client = self.get_cache_client()
        if not client:
            return []
        
        try:
            # Get all task keys
            task_keys = client.keys("task:*")
            active_tasks = []
            
            for key in task_keys:
                task_data = self.cache_get(key.decode('utf-8'))
                if task_data and task_data.get('status') in ['pending', 'processing']:
                    active_tasks.append(task_data.get('id'))
            
            return active_tasks
            
        except Exception as e:
            logger.error(f"Error getting active tasks: {str(e)}")
            return []
    
    # Statistics caching
    
    def cache_analysis_stats(self, stats: Dict[str, Any]) -> bool:
        """Cache analysis statistics"""
        return self.cache_set("analysis_stats", stats, ttl=self.stats_ttl)
    
    def get_cached_analysis_stats(self) -> Optional[Dict[str, Any]]:
        """Get cached analysis statistics"""
        return self.cache_get("analysis_stats")
    
    # Session management
    
    def save_user_session(self, session_id: str, session_data: Dict[str, Any], ttl: int = 3600) -> bool:
        """Save user session data"""
        key = f"session:{session_id}"
        return self.cache_set(key, session_data, ttl=ttl)
    
    def get_user_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get user session data"""
        key = f"session:{session_id}"
        return self.cache_get(key)
    
    def delete_user_session(self, session_id: str) -> bool:
        """Delete user session"""
        key = f"session:{session_id}"
        return self.cache_delete(key)
    
    # Pub/Sub methods for real-time updates
    
    def publish_task_update(self, task_id: str, update_data: Dict[str, Any]) -> bool:
        """Publish task update to subscribers"""
        client = self.get_pubsub_client()
        if not client:
            return False
        
        try:
            channel = f"task_updates:{task_id}"
            message = json.dumps(update_data, default=str)
            client.publish(channel, message)
            return True
            
        except Exception as e:
            logger.error(f"Error publishing task update {task_id}: {str(e)}")
            return False
    
    def subscribe_to_task_updates(self, task_id: str):
        """Subscribe to task updates"""
        client = self.get_pubsub_client()
        if not client:
            return None
        
        try:
            pubsub = client.pubsub()
            channel = f"task_updates:{task_id}"
            pubsub.subscribe(channel)
            return pubsub
            
        except Exception as e:
            logger.error(f"Error subscribing to task updates {task_id}: {str(e)}")
            return None
    
    def close_connections(self):
        """Close all Redis connections"""
        try:
            if self.cache_pool:
                self.cache_pool.disconnect()
            if self.queue_pool:
                self.queue_pool.disconnect()
            if self.pubsub_pool:
                self.pubsub_pool.disconnect()
            
            logger.info("Redis connections closed")
            
        except Exception as e:
            logger.error(f"Error closing Redis connections: {str(e)}")

# Global Redis service instance
redis_service = RedisService()