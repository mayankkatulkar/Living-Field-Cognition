"""
Rate limiting with Redis (Upstash) or in-memory fallback.

Security considerations:
- Redis is preferred for multi-instance deployments
- In-memory fallback works for single-instance
- Uses sliding window algorithm
- Different limits can be set per endpoint
"""

import time
from collections import defaultdict
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Callable

from fastapi import HTTPException, Request, status

from app.config import get_settings

# In-memory storage for rate limiting (fallback)
_memory_store: dict[str, list[float]] = defaultdict(list)


@dataclass
class RateLimitResult:
    """Result of a rate limit check."""
    
    allowed: bool
    remaining: int
    reset_after: float  # Seconds until window resets


class RateLimiter:
    """
    Rate limiter with Redis or in-memory backend.
    
    Uses a sliding window approach:
    - Track timestamps of requests in the window
    - Remove timestamps older than the window
    - Count remaining timestamps
    """
    
    def __init__(
        self,
        requests_per_minute: int | None = None,
        redis_url: str | None = None,
    ):
        settings = get_settings()
        self.requests_per_minute = requests_per_minute or settings.rate_limit_requests_per_minute
        self.window_seconds = 60
        self.redis_url = redis_url or settings.redis_url
        self._redis_client = None
    
    async def _get_redis(self):
        """Get or create Redis client."""
        if self._redis_client is None and self.redis_url:
            try:
                import redis.asyncio as redis
                self._redis_client = redis.from_url(
                    self.redis_url,
                    decode_responses=True,
                )
            except Exception:
                # Fall back to memory if Redis unavailable
                self._redis_client = False
        return self._redis_client if self._redis_client else None
    
    async def check(self, key: str) -> RateLimitResult:
        """
        Check if a request is allowed under the rate limit.
        
        Args:
            key: Unique identifier for the rate limit bucket (e.g., IP, user ID).
            
        Returns:
            RateLimitResult with allowed status and remaining quota.
        """
        redis = await self._get_redis()
        
        if redis:
            return await self._check_redis(redis, key)
        else:
            return self._check_memory(key)
    
    async def _check_redis(self, redis, key: str) -> RateLimitResult:
        """Check rate limit using Redis."""
        now = time.time()
        window_start = now - self.window_seconds
        redis_key = f"ratelimit:{key}"
        
        # Use pipeline for atomic operations
        async with redis.pipeline() as pipe:
            # Remove old entries
            await pipe.zremrangebyscore(redis_key, 0, window_start)
            # Add current request
            await pipe.zadd(redis_key, {str(now): now})
            # Count entries in window
            await pipe.zcard(redis_key)
            # Set TTL
            await pipe.expire(redis_key, self.window_seconds)
            
            results = await pipe.execute()
            count = results[2]
        
        allowed = count <= self.requests_per_minute
        remaining = max(0, self.requests_per_minute - count)
        
        return RateLimitResult(
            allowed=allowed,
            remaining=remaining,
            reset_after=self.window_seconds,
        )
    
    def _check_memory(self, key: str) -> RateLimitResult:
        """Check rate limit using in-memory storage."""
        now = time.time()
        window_start = now - self.window_seconds
        
        # Clean old entries
        _memory_store[key] = [
            ts for ts in _memory_store[key]
            if ts > window_start
        ]
        
        # Add current request
        _memory_store[key].append(now)
        
        count = len(_memory_store[key])
        allowed = count <= self.requests_per_minute
        remaining = max(0, self.requests_per_minute - count)
        
        return RateLimitResult(
            allowed=allowed,
            remaining=remaining,
            reset_after=self.window_seconds,
        )


# Global rate limiter instance
_rate_limiter: RateLimiter | None = None


def get_rate_limiter() -> RateLimiter:
    """Get or create the global rate limiter."""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


def rate_limit_key_func(request: Request) -> str:
    """
    Default function to extract rate limit key from request.
    
    Uses X-Forwarded-For header if present (for proxied requests),
    otherwise falls back to client host.
    """
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        # Take the first IP in the chain
        return forwarded_for.split(",")[0].strip()
    
    if request.client:
        return request.client.host
    
    return "unknown"


async def check_rate_limit(
    request: Request,
    key_func: Callable[[Request], str] = rate_limit_key_func,
) -> None:
    """
    Check rate limit and raise HTTPException if exceeded.
    
    Usage as a dependency:
        @router.post("/endpoint")
        async def endpoint(
            request: Request,
            _: None = Depends(check_rate_limit),
        ):
            ...
    """
    limiter = get_rate_limiter()
    key = key_func(request)
    
    result = await limiter.check(key)
    
    if not result.allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={
                "Retry-After": str(int(result.reset_after)),
                "X-RateLimit-Remaining": str(result.remaining),
            },
        )
