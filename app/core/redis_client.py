
import redis.asyncio as aioredis
from app.core.config import settings

# One client, reused for all Redis operations
redis = aioredis.Redis(
    host=settings.REDIS_HOST,
    port=settings.REDIS_PORT,
    decode_responses=True,    # returns str instead of bytes
)