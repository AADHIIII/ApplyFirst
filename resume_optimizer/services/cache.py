"""Caching service for performance optimization."""

import asyncio
import hashlib
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Union
from dataclasses import dataclass, asdict
import weakref

logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry with metadata."""
    data: Any
    created_at: datetime
    expires_at: datetime
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    
    def is_expired(self) -> bool:
        """Check if cache entry is expired."""
        return datetime.now() > self.expires_at
    
    def access(self) -> Any:
        """Access the cached data and update metadata."""
        self.access_count += 1
        self.last_accessed = datetime.now()
        return self.data


class MemoryCache:
    """In-memory cache with TTL and LRU eviction."""
    
    def __init__(self, max_size: int = 1000, default_ttl_minutes: int = 30):
        """Initialize the cache.
        
        Args:
            max_size: Maximum number of entries to store
            default_ttl_minutes: Default TTL for cache entries in minutes
        """
        self.max_size = max_size
        self.default_ttl = timedelta(minutes=default_ttl_minutes)
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = asyncio.Lock()
        
        # Start cleanup task
        self._cleanup_task = asyncio.create_task(self._periodic_cleanup())
        
        # Use weak reference to avoid circular references
        self._finalizer = weakref.finalize(self, self._cleanup)
    
    def _cleanup(self):
        """Cleanup method called on garbage collection."""
        if hasattr(self, '_cleanup_task') and not self._cleanup_task.done():
            self._cleanup_task.cancel()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        async with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            
            if entry.is_expired():
                del self._cache[key]
                logger.debug(f"Cache entry expired and removed: {key}")
                return None
            
            return entry.access()
    
    async def set(self, key: str, value: Any, ttl_minutes: Optional[int] = None) -> None:
        """Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl_minutes: TTL in minutes (uses default if None)
        """
        async with self._lock:
            ttl = timedelta(minutes=ttl_minutes) if ttl_minutes else self.default_ttl
            expires_at = datetime.now() + ttl
            
            entry = CacheEntry(
                data=value,
                created_at=datetime.now(),
                expires_at=expires_at
            )
            
            self._cache[key] = entry
            
            # Evict if over max size
            if len(self._cache) > self.max_size:
                await self._evict_lru()
            
            logger.debug(f"Cache entry set: {key} (expires: {expires_at})")
    
    async def delete(self, key: str) -> bool:
        """Delete entry from cache.
        
        Args:
            key: Cache key
            
        Returns:
            True if entry was deleted, False if not found
        """
        async with self._lock:
            if key in self._cache:
                del self._cache[key]
                logger.debug(f"Cache entry deleted: {key}")
                return True
            return False
    
    async def clear(self) -> None:
        """Clear all cache entries."""
        async with self._lock:
            self._cache.clear()
            logger.info("Cache cleared")
    
    async def _evict_lru(self) -> None:
        """Evict least recently used entries."""
        if not self._cache:
            return
        
        # Sort by last accessed time (None values go first)
        sorted_entries = sorted(
            self._cache.items(),
            key=lambda x: x[1].last_accessed or datetime.min
        )
        
        # Remove oldest 10% of entries
        num_to_remove = max(1, len(self._cache) // 10)
        for i in range(num_to_remove):
            key, _ = sorted_entries[i]
            del self._cache[key]
            logger.debug(f"LRU evicted cache entry: {key}")
    
    async def _periodic_cleanup(self) -> None:
        """Periodically clean up expired entries."""
        while True:
            try:
                await asyncio.sleep(300)  # Run every 5 minutes
                await self._cleanup_expired()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cache cleanup: {e}")
    
    async def _cleanup_expired(self) -> None:
        """Remove expired entries."""
        async with self._lock:
            expired_keys = [
                key for key, entry in self._cache.items()
                if entry.is_expired()
            ]
            
            for key in expired_keys:
                del self._cache[key]
            
            if expired_keys:
                logger.debug(f"Cleaned up {len(expired_keys)} expired cache entries")
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        async with self._lock:
            total_entries = len(self._cache)
            expired_count = sum(1 for entry in self._cache.values() if entry.is_expired())
            
            if total_entries > 0:
                avg_access_count = sum(entry.access_count for entry in self._cache.values()) / total_entries
                oldest_entry = min(self._cache.values(), key=lambda x: x.created_at)
                newest_entry = max(self._cache.values(), key=lambda x: x.created_at)
            else:
                avg_access_count = 0
                oldest_entry = None
                newest_entry = None
            
            return {
                'total_entries': total_entries,
                'expired_entries': expired_count,
                'max_size': self.max_size,
                'utilization': total_entries / self.max_size if self.max_size > 0 else 0,
                'avg_access_count': avg_access_count,
                'oldest_entry_age': (datetime.now() - oldest_entry.created_at).total_seconds() if oldest_entry else 0,
                'newest_entry_age': (datetime.now() - newest_entry.created_at).total_seconds() if newest_entry else 0
            }


class GeminiResponseCache:
    """Specialized cache for Gemini API responses."""
    
    def __init__(self, cache: MemoryCache):
        """Initialize with underlying cache.
        
        Args:
            cache: Underlying cache implementation
        """
        self.cache = cache
    
    def _generate_cache_key(self, prompt: str, **kwargs) -> str:
        """Generate cache key for Gemini request.
        
        Args:
            prompt: The prompt text
            **kwargs: Additional parameters
            
        Returns:
            Cache key string
        """
        # Create a deterministic key based on prompt and parameters
        key_data = {
            'prompt': prompt.strip(),
            'params': sorted(kwargs.items())
        }
        
        key_string = json.dumps(key_data, sort_keys=True)
        return f"gemini:{hashlib.sha256(key_string.encode()).hexdigest()[:16]}"
    
    async def get_response(self, prompt: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Get cached Gemini response.
        
        Args:
            prompt: The prompt text
            **kwargs: Additional parameters
            
        Returns:
            Cached response or None
        """
        cache_key = self._generate_cache_key(prompt, **kwargs)
        return await self.cache.get(cache_key)
    
    async def cache_response(self, prompt: str, response: Dict[str, Any], ttl_minutes: int = 60, **kwargs) -> None:
        """Cache Gemini response.
        
        Args:
            prompt: The prompt text
            response: API response to cache
            ttl_minutes: TTL for cached response
            **kwargs: Additional parameters used in the request
        """
        cache_key = self._generate_cache_key(prompt, **kwargs)
        await self.cache.set(cache_key, response, ttl_minutes)
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache entries matching a pattern.
        
        Args:
            pattern: Pattern to match against cache keys
            
        Returns:
            Number of entries invalidated
        """
        # This is a simple implementation - in production you might want more sophisticated pattern matching
        count = 0
        async with self.cache._lock:
            keys_to_delete = [key for key in self.cache._cache.keys() if pattern in key]
            for key in keys_to_delete:
                del self.cache._cache[key]
                count += 1
        
        logger.info(f"Invalidated {count} cache entries matching pattern: {pattern}")
        return count


# Global cache instances
_memory_cache: Optional[MemoryCache] = None
_gemini_cache: Optional[GeminiResponseCache] = None


def get_memory_cache() -> MemoryCache:
    """Get or create the global memory cache instance."""
    global _memory_cache
    if _memory_cache is None:
        _memory_cache = MemoryCache(max_size=1000, default_ttl_minutes=30)
    return _memory_cache


def get_gemini_cache() -> GeminiResponseCache:
    """Get or create the global Gemini cache instance."""
    global _gemini_cache
    if _gemini_cache is None:
        _gemini_cache = GeminiResponseCache(get_memory_cache())
    return _gemini_cache


async def clear_all_caches() -> None:
    """Clear all caches."""
    if _memory_cache:
        await _memory_cache.clear()
    logger.info("All caches cleared")