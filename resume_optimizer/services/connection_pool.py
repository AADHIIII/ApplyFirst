"""Connection pool management for HTTP requests."""

import asyncio
import logging
from typing import Dict, Optional, Any
from contextlib import asynccontextmanager

import httpx

logger = logging.getLogger(__name__)


class ConnectionPoolManager:
    """Manages HTTP connection pools for optimal performance."""
    
    def __init__(
        self,
        max_connections: int = 100,
        max_keepalive_connections: int = 20,
        keepalive_expiry: float = 30.0,
        timeout: float = 30.0,
        retries: int = 3
    ):
        """Initialize connection pool manager.
        
        Args:
            max_connections: Maximum number of connections in pool
            max_keepalive_connections: Maximum number of keep-alive connections
            keepalive_expiry: Keep-alive connection expiry time in seconds
            timeout: Request timeout in seconds
            retries: Number of retry attempts
        """
        self.max_connections = max_connections
        self.max_keepalive_connections = max_keepalive_connections
        self.keepalive_expiry = keepalive_expiry
        self.timeout = timeout
        self.retries = retries
        
        # Connection pools for different purposes
        self._pools: Dict[str, httpx.AsyncClient] = {}
        self._lock = asyncio.Lock()
        
        # Default headers for web scraping
        self.default_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
    
    async def get_client(self, pool_name: str = "default", **kwargs) -> httpx.AsyncClient:
        """Get or create an HTTP client from the pool.
        
        Args:
            pool_name: Name of the connection pool
            **kwargs: Additional client configuration
            
        Returns:
            Configured HTTP client
        """
        async with self._lock:
            if pool_name not in self._pools:
                # Create new client with optimized settings
                limits = httpx.Limits(
                    max_connections=self.max_connections,
                    max_keepalive_connections=self.max_keepalive_connections,
                    keepalive_expiry=self.keepalive_expiry
                )
                
                timeout = httpx.Timeout(
                    connect=kwargs.get('connect_timeout', 10.0),
                    read=kwargs.get('read_timeout', self.timeout),
                    write=kwargs.get('write_timeout', 10.0),
                    pool=kwargs.get('pool_timeout', 10.0)
                )
                
                headers = {**self.default_headers, **kwargs.get('headers', {})}
                
                client = httpx.AsyncClient(
                    limits=limits,
                    timeout=timeout,
                    headers=headers,
                    follow_redirects=kwargs.get('follow_redirects', True),
                    verify=kwargs.get('verify', True),
                    http2=kwargs.get('http2', True)  # Enable HTTP/2 for better performance
                )
                
                self._pools[pool_name] = client
                logger.info(f"Created new HTTP client pool: {pool_name}")
            
            return self._pools[pool_name]
    
    async def close_pool(self, pool_name: str) -> None:
        """Close a specific connection pool.
        
        Args:
            pool_name: Name of the pool to close
        """
        async with self._lock:
            if pool_name in self._pools:
                await self._pools[pool_name].aclose()
                del self._pools[pool_name]
                logger.info(f"Closed HTTP client pool: {pool_name}")
    
    async def close_all_pools(self) -> None:
        """Close all connection pools."""
        async with self._lock:
            for pool_name, client in self._pools.items():
                await client.aclose()
                logger.info(f"Closed HTTP client pool: {pool_name}")
            self._pools.clear()
    
    @asynccontextmanager
    async def get_session(self, pool_name: str = "default", **kwargs):
        """Get a session context manager for making requests.
        
        Args:
            pool_name: Name of the connection pool
            **kwargs: Additional client configuration
            
        Yields:
            HTTP client session
        """
        client = await self.get_client(pool_name, **kwargs)
        try:
            yield client
        except Exception as e:
            logger.error(f"Error in HTTP session: {e}")
            raise
    
    async def request_with_retry(
        self,
        method: str,
        url: str,
        pool_name: str = "default",
        max_retries: Optional[int] = None,
        backoff_factor: float = 1.0,
        **kwargs
    ) -> httpx.Response:
        """Make HTTP request with retry logic.
        
        Args:
            method: HTTP method
            url: Request URL
            pool_name: Connection pool to use
            max_retries: Maximum retry attempts (uses default if None)
            backoff_factor: Backoff multiplier for retries
            **kwargs: Additional request parameters
            
        Returns:
            HTTP response
            
        Raises:
            httpx.HTTPError: If all retry attempts fail
        """
        client = await self.get_client(pool_name)
        max_retries = max_retries or self.retries
        
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                response = await client.request(method, url, **kwargs)
                response.raise_for_status()
                return response
                
            except (httpx.TimeoutException, httpx.ConnectError, httpx.ReadError) as e:
                last_exception = e
                if attempt < max_retries:
                    delay = backoff_factor * (2 ** attempt)
                    logger.warning(f"Request failed (attempt {attempt + 1}/{max_retries + 1}), retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                    continue
                break
                
            except httpx.HTTPStatusError as e:
                # Don't retry client errors (4xx), but retry server errors (5xx)
                if 400 <= e.response.status_code < 500:
                    raise e
                
                last_exception = e
                if attempt < max_retries:
                    delay = backoff_factor * (2 ** attempt)
                    logger.warning(f"Server error (attempt {attempt + 1}/{max_retries + 1}), retrying in {delay}s: {e}")
                    await asyncio.sleep(delay)
                    continue
                break
        
        # All retries failed
        if last_exception:
            raise last_exception
        else:
            raise httpx.HTTPError(f"Request failed after {max_retries + 1} attempts")
    
    async def get_pool_stats(self) -> Dict[str, Any]:
        """Get statistics for all connection pools.
        
        Returns:
            Dictionary with pool statistics
        """
        stats = {}
        async with self._lock:
            for pool_name, client in self._pools.items():
                # Get connection pool info if available
                pool_info = {}
                if hasattr(client, '_transport') and hasattr(client._transport, '_pool'):
                    pool = client._transport._pool
                    pool_info = {
                        'active_connections': len(getattr(pool, '_connections', [])),
                        'keepalive_connections': len(getattr(pool, '_keepalive_connections', [])),
                    }
                
                stats[pool_name] = {
                    'is_closed': client.is_closed,
                    'pool_info': pool_info
                }
        
        return stats


# Global connection pool manager
_pool_manager: Optional[ConnectionPoolManager] = None


def get_connection_pool_manager() -> ConnectionPoolManager:
    """Get or create the global connection pool manager."""
    global _pool_manager
    if _pool_manager is None:
        _pool_manager = ConnectionPoolManager()
    return _pool_manager


async def close_all_connections():
    """Close all connection pools."""
    global _pool_manager
    if _pool_manager:
        await _pool_manager.close_all_pools()
        _pool_manager = None