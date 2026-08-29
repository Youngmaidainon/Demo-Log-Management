"""
Retention service — manages daily partitions and cleans up old data.
"""

import logging
from datetime import datetime, timezone, timedelta
from app.database import get_pool
from app.config import settings

logger = logging.getLogger(__name__)


async def run_retention():
    """
    Called periodically (e.g., once per hour) to:
    1. Create partitions for upcoming days (next 3 days)
    2. Drop partitions older than retention_days
    """
    try:
        pool = await get_pool()
    except Exception as e:
        logger.error(f"Retention: cannot get DB pool: {e}")
        return

    async with pool.acquire() as conn:
        # Create partitions for the next 3 days across all tenants
        today = datetime.now(timezone.utc).date()
        
        tenants = await conn.fetch("SELECT name FROM tenants")
        for t in tenants:
            tenant_name = t["name"]
            for offset in range(-1, 4):
                target_date = today + timedelta(days=offset)
                try:
                    await conn.execute("SELECT create_daily_partition($1, $2)", target_date, tenant_name)
                except Exception as e:
                    logger.warning(f"Could not create partition for {tenant_name} on {target_date}: {e}")

        # Drop old partitions across all schemas
        try:
            await conn.execute("SELECT drop_old_partitions($1)", settings.retention_days)
        except Exception as e:
            logger.error(f"Error dropping old partitions: {e}")

    logger.info("Retention maintenance completed")
