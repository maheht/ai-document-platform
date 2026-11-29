
import redis.asyncio as redis

from app.core.config import settings


# Create a shared Redis connection pool
redis_client = redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True
)


async def get_redis():
    """
    Provide Redis connection to API endpoints.
    """
    return redis_client


async def close_redis():
    """
    Close Redis connections when the application shuts down.
    """
    await redis_client.aclose()
