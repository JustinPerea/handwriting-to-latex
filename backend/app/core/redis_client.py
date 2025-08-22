"""
Redis client for caching and rate limiting.

This module provides Redis integration for caching processed equations,
rate limiting users, and managing session data.
"""

import redis.asyncio as redis
import json
import asyncio
from typing import Optional, Any, Dict
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, asdict

from app.core.config import settings, get_redis_url
from app.core.logging import get_logger
from app.models.schemas import ConfidenceScores, RateLimitStatus

logger = get_logger(__name__)

# Global Redis connection
redis_client: Optional[redis.Redis] = None


@dataclass
class CachedEquation:
    """Cached equation data structure."""
    latex: str
    confidence_scores: Dict[str, Any]
    processing_time_ms: int
    provider: str
    cached_at: str
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CachedEquation':
        """Create CachedEquation from dictionary."""
        return cls(**data)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)


async def init_redis() -> None:
    """Initialize Redis connection."""
    global redis_client
    
    try:
        redis_client = redis.from_url(
            get_redis_url(),
            decode_responses=True,
            retry_on_timeout=True,
            socket_connect_timeout=5,
            socket_keepalive=True,
            socket_keepalive_options={}
        )
        
        # Test connection
        await redis_client.ping()
        logger.info("Redis connection initialized successfully")
        
    except Exception as e:
        logger.error("Failed to initialize Redis", error=str(e))
        # Don't raise - allow application to run without Redis
        redis_client = None


async def get_redis() -> Optional[redis.Redis]:
    """Get Redis client instance."""
    return redis_client


class RedisService:
    """Service class for Redis operations."""
    
    def __init__(self):
        self.client = redis_client
    
    async def cache_equation(
        self, 
        image_hash: str, 
        latex: str, 
        confidence_scores: ConfidenceScores,
        processing_time_ms: int,
        provider: str
    ) -> bool:
        """
        Cache processed equation by image hash.
        
        Args:
            image_hash: SHA-256 hash of the original image
            latex: Generated LaTeX string
            confidence_scores: Confidence data
            processing_time_ms: Processing time
            provider: OCR provider used
            
        Returns:
            True if cached successfully, False otherwise
        """
        if not self.client:
            return False
        
        try:
            cache_key = f"equation:{image_hash}"
            cached_data = CachedEquation(
                latex=latex,
                confidence_scores=confidence_scores.model_dump(),
                processing_time_ms=processing_time_ms,
                provider=provider,
                cached_at=datetime.now(timezone.utc).isoformat()
            )
            
            await self.client.setex(
                cache_key,
                settings.REDIS_CACHE_TTL,
                json.dumps(cached_data.to_dict())
            )
            
            logger.info("equation_cached", image_hash=image_hash[:16], provider=provider)
            return True
            
        except Exception as e:
            logger.error("cache_equation_failed", error=str(e), image_hash=image_hash[:16])
            return False
    
    async def get_cached_equation(self, image_hash: str) -> Optional[CachedEquation]:
        """
        Retrieve cached equation by image hash.
        
        Args:
            image_hash: SHA-256 hash of the image
            
        Returns:
            CachedEquation if found, None otherwise
        """
        if not self.client:
            return None
        
        try:
            cache_key = f"equation:{image_hash}"
            cached_json = await self.client.get(cache_key)
            
            if cached_json:
                cached_data = json.loads(cached_json)
                logger.info("equation_cache_hit", image_hash=image_hash[:16])
                return CachedEquation.from_dict(cached_data)
            
            return None
            
        except Exception as e:
            logger.error("get_cached_equation_failed", error=str(e), image_hash=image_hash[:16])
            return None
    
    async def check_rate_limit(self, user_id: str, tier: str = "free") -> RateLimitStatus:
        """
        Check and update rate limit for user.
        
        Args:
            user_id: User identifier
            tier: User tier (free, student, premium)
            
        Returns:
            RateLimitStatus with current usage
        """
        if not self.client:
            # If Redis is unavailable, allow request but log warning
            logger.warning("redis_unavailable_rate_limit_bypass", user_id=user_id)
            return RateLimitStatus(
                requests_used=0,
                requests_limit=settings.RATE_LIMIT_FREE_TIER,
                reset_time=datetime.now(timezone.utc) + timedelta(hours=1)
            )
        
        try:
            # Get rate limits based on tier
            if tier == "student":
                limit = settings.RATE_LIMIT_STUDENT_TIER
                window_key = f"rate_limit:{user_id}:monthly"
                reset_time = self._get_next_month()
            else:
                limit = settings.RATE_LIMIT_FREE_TIER
                window_key = f"rate_limit:{user_id}:hourly"
                reset_time = self._get_next_hour()
            
            # Get current usage
            current_usage = await self.client.get(window_key)
            requests_used = int(current_usage) if current_usage else 0
            
            return RateLimitStatus(
                requests_used=requests_used,
                requests_limit=limit,
                reset_time=reset_time
            )
            
        except Exception as e:
            logger.error("rate_limit_check_failed", error=str(e), user_id=user_id)
            # On error, allow request
            return RateLimitStatus(
                requests_used=0,
                requests_limit=settings.RATE_LIMIT_FREE_TIER,
                reset_time=datetime.now(timezone.utc) + timedelta(hours=1)
            )
    
    async def increment_rate_limit(self, user_id: str, tier: str = "free") -> RateLimitStatus:
        """
        Increment rate limit counter for user.
        
        Args:
            user_id: User identifier
            tier: User tier (free, student, premium)
            
        Returns:
            Updated RateLimitStatus
        """
        if not self.client:
            return RateLimitStatus(
                requests_used=1,
                requests_limit=settings.RATE_LIMIT_FREE_TIER,
                reset_time=datetime.now(timezone.utc) + timedelta(hours=1)
            )
        
        try:
            # Determine window and limits
            if tier == "student":
                limit = settings.RATE_LIMIT_STUDENT_TIER
                window_key = f"rate_limit:{user_id}:monthly"
                ttl = int(timedelta(days=31).total_seconds())  # ~1 month
                reset_time = self._get_next_month()
            else:
                limit = settings.RATE_LIMIT_FREE_TIER
                window_key = f"rate_limit:{user_id}:hourly"
                ttl = int(timedelta(hours=1).total_seconds())
                reset_time = self._get_next_hour()
            
            # Increment counter atomically
            async with self.client.pipeline() as pipe:
                await pipe.incr(window_key)
                await pipe.expire(window_key, ttl)
                results = await pipe.execute()
                
            new_count = results[0]
            
            logger.info(
                "rate_limit_incremented",
                user_id=user_id,
                tier=tier,
                requests_used=new_count,
                requests_limit=limit
            )
            
            return RateLimitStatus(
                requests_used=new_count,
                requests_limit=limit,
                reset_time=reset_time
            )
            
        except Exception as e:
            logger.error("rate_limit_increment_failed", error=str(e), user_id=user_id)
            return RateLimitStatus(
                requests_used=1,
                requests_limit=settings.RATE_LIMIT_FREE_TIER,
                reset_time=datetime.now(timezone.utc) + timedelta(hours=1)
            )
    
    async def store_session_data(self, session_id: str, data: Dict[str, Any], ttl: int = 3600) -> bool:
        """Store session data with TTL."""
        if not self.client:
            return False
        
        try:
            session_key = f"session:{session_id}"
            await self.client.setex(session_key, ttl, json.dumps(data))
            return True
        except Exception as e:
            logger.error("store_session_failed", error=str(e), session_id=session_id)
            return False
    
    async def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve session data."""
        if not self.client:
            return None
        
        try:
            session_key = f"session:{session_id}"
            data = await self.client.get(session_key)
            return json.loads(data) if data else None
        except Exception as e:
            logger.error("get_session_failed", error=str(e), session_id=session_id)
            return None
    
    async def delete_session_data(self, session_id: str) -> bool:
        """Delete session data."""
        if not self.client:
            return False
        
        try:
            session_key = f"session:{session_id}"
            await self.client.delete(session_key)
            return True
        except Exception as e:
            logger.error("delete_session_failed", error=str(e), session_id=session_id)
            return False
    
    def _get_next_hour(self) -> datetime:
        """Get the start of the next hour."""
        now = datetime.now(timezone.utc)
        return now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    
    def _get_next_month(self) -> datetime:
        """Get the start of the next month."""
        now = datetime.now(timezone.utc)
        if now.month == 12:
            return datetime(now.year + 1, 1, 1)
        else:
            return datetime(now.year, now.month + 1, 1)
    
    async def health_check(self) -> bool:
        """Check if Redis is accessible."""
        if not self.client:
            return False
        
        try:
            await self.client.ping()
            return True
        except Exception:
            return False