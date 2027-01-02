import time
from typing import Any

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.redis import get_redis_client
from app.core.telemetry import logger

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", status_code=status.HTTP_200_OK)
def liveness_probe() -> dict[str, Any]:
    """Liveness probe to verify process is running."""
    return {"status": "UP", "timestamp": time.time(), "component": "maricho-api"}


@router.get("/ready", status_code=status.HTTP_200_OK)
async def readiness_probe(
    response: Response,
    db: AsyncSession = Depends(get_db_session),
    redis_client: aioredis.Redis = Depends(get_redis_client),
) -> dict[str, Any]:
    """
    Readiness probe to verify downstream dependencies (PostgreSQL, Redis).
    """
    health_status = "UP"
    details: dict[str, Any] = {}

    # 1. Verify PostgreSQL
    try:
        start_time = time.monotonic()
        await db.execute(text("SELECT 1"))
        details["database"] = {
            "status": "UP",
            "latency_ms": round((time.monotonic() - start_time) * 1000, 2),
        }
    except Exception as exc:
        health_status = "DOWN"
        details["database"] = {"status": "DOWN", "error": str(exc)}
        logger.error(f"Readiness database error: {exc}", exc_info=True)

    # 2. Verify Redis
    try:
        start_time = time.monotonic()
        await redis_client.ping()
        details["redis"] = {
            "status": "UP",
            "latency_ms": round((time.monotonic() - start_time) * 1000, 2),
        }
    except Exception as exc:
        health_status = "DOWN"
        details["redis"] = {"status": "DOWN", "error": str(exc)}
        logger.error(f"Readiness redis error: {exc}", exc_info=True)

    if health_status == "DOWN":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {"status": health_status, "timestamp": time.time(), "dependencies": details}
