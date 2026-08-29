"""Stats router — dashboard summary and timeline endpoints."""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.database import get_pool, get_logs_table_expr
from app.middleware.auth import get_current_user, get_tenant_filter, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stats", tags=["Dashboard"])


def _build_stats_where(
    user: CurrentUser,
    tenant: str | None,
    source: str | None,
    time_from: datetime | None,
    time_to: datetime | None,
) -> tuple[str, str | None, datetime, datetime, list, int]:
    """Build a shared WHERE clause for stats endpoints.

    Returns:
        (where_clause, tenant_filter, time_from, time_to, params, next_param_idx)
    """
    tenant_filter = get_tenant_filter(user)
    if tenant_filter:
        tenant = tenant_filter

    # Default time range: last 24 hours
    if not time_from:
        time_from = datetime.now(timezone.utc) - timedelta(hours=24)
    if not time_to:
        time_to = datetime.now(timezone.utc)

    conditions = ["timestamp >= $1", "timestamp <= $2"]
    params: list = [time_from, time_to]
    param_idx = 3

    if tenant:
        conditions.append(f"tenant = ${param_idx}")
        params.append(tenant)
        param_idx += 1

    if source:
        conditions.append(f"source = ${param_idx}")
        params.append(source)
        param_idx += 1

    where = " AND ".join(conditions)
    return where, tenant_filter, time_from, time_to, params, param_idx

@router.get("/summary")
async def get_summary(
    user: CurrentUser = Depends(get_current_user),
    tenant: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    time_from: Optional[datetime] = Query(None, alias="from"),
    time_to: Optional[datetime] = Query(None, alias="to"),
):
    """
    Get dashboard summary: Top IPs, Top Users, Top Event Types, total counts.
    Respects tenant isolation for Viewer users.
    """
    where, tenant_filter, time_from, time_to, params, param_idx = _build_stats_where(
        user, tenant, source, time_from, time_to
    )

    pool = await get_pool()
    async with pool.acquire() as conn:
        logs_table = await get_logs_table_expr(conn, tenant_filter)

        # Total event count
        total_count = await conn.fetchval(
            f"SELECT COUNT(*) FROM {logs_table} AS logs WHERE {where}", *params
        )

        # Top 10 Source IPs
        if "src_ip" in user.restricted_fields:
            top_ips = []
            unique_ips_count = 0
        else:
            top_ips = await conn.fetch(
                f"""SELECT src_ip AS label, COUNT(*) AS count
                    FROM {logs_table} AS logs WHERE {where} AND src_ip IS NOT NULL
                    GROUP BY src_ip ORDER BY count DESC LIMIT 10""",
                *params,
            )
            unique_ips_count = await conn.fetchval(
                f"SELECT COUNT(DISTINCT src_ip) FROM {logs_table} AS logs WHERE {where} AND src_ip IS NOT NULL", *params
            )

        # Top 10 Users
        if "user" in user.restricted_fields:
            top_users = []
        else:
            top_users = await conn.fetch(
                f"""SELECT "user" AS label, COUNT(*) AS count
                    FROM {logs_table} AS logs WHERE {where} AND "user" IS NOT NULL
                    GROUP BY "user" ORDER BY count DESC LIMIT 10""",
                *params,
            )

        # Top 10 Event Types
        if "event_type" in user.restricted_fields:
            top_event_types = []
            unique_events_count = 0
        else:
            top_event_types = await conn.fetch(
                f"""SELECT event_type AS label, COUNT(*) AS count
                    FROM {logs_table} AS logs WHERE {where} AND event_type IS NOT NULL
                    GROUP BY event_type ORDER BY count DESC LIMIT 10""",
                *params,
            )
            unique_events_count = await conn.fetchval(
                f"SELECT COUNT(DISTINCT event_type) FROM {logs_table} AS logs WHERE {where} AND event_type IS NOT NULL", *params
            )

        # Count by source
        if "source" in user.restricted_fields:
            sources_breakdown = []
            unique_sources_count = 0
        else:
            sources_breakdown = await conn.fetch(
                f"""SELECT source AS label, COUNT(*) AS count
                    FROM {logs_table} AS logs WHERE {where} AND source IS NOT NULL
                    GROUP BY source ORDER BY count DESC""",
                *params,
            )
            unique_sources_count = await conn.fetchval(
                f"SELECT COUNT(DISTINCT source) FROM {logs_table} AS logs WHERE {where} AND source IS NOT NULL", *params
            )

        # Count by severity
        if "severity" in user.restricted_fields:
            severity_breakdown = []
        else:
            severity_breakdown = await conn.fetch(
                f"""SELECT severity AS label, COUNT(*) AS count
                    FROM {logs_table} AS logs WHERE {where}
                    GROUP BY severity ORDER BY severity""",
                *params,
            )

    return {
        "total_events": total_count,
        "unique_ips": unique_ips_count,
        "unique_event_types": unique_events_count,
        "unique_sources": unique_sources_count,
        "time_range": {
            "from": time_from.isoformat(),
            "to": time_to.isoformat(),
        },
        "top_ips": [{"label": r["label"], "count": r["count"]} for r in top_ips],
        "top_users": [{"label": r["label"], "count": r["count"]} for r in top_users],
        "top_event_types": [{"label": r["label"], "count": r["count"]} for r in top_event_types],
        "sources": [{"label": r["label"], "count": r["count"]} for r in sources_breakdown],
        "severity": [{"label": r["label"], "count": r["count"]} for r in severity_breakdown],
    }


@router.get("/timeline")
async def get_timeline(
    user: CurrentUser = Depends(get_current_user),
    tenant: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    time_from: Optional[datetime] = Query(None, alias="from"),
    time_to: Optional[datetime] = Query(None, alias="to"),
    interval: str = Query("1h", description="Bucket interval: 5m, 15m, 1h, 6h, 1d"),
):
    """
    Get event counts bucketed by time interval for timeline charts.
    """
    where, tenant_filter, time_from, time_to, params, param_idx = _build_stats_where(
        user, tenant, source, time_from, time_to
    )

    pool = await get_pool()
    async with pool.acquire() as conn:
        logs_table = await get_logs_table_expr(conn, tenant_filter)

        trunc_map = {
            "5m": "minute",
            "15m": "minute",
            "1h": "hour",
            "6h": "hour",
            "1d": "day",
        }
        trunc_to = trunc_map.get(interval, "hour")

        rows = await conn.fetch(
            f"""SELECT
                    date_trunc('{trunc_to}', timestamp) AS bucket,
                    COUNT(*) AS count
                FROM {logs_table} AS logs
                WHERE {where}
                GROUP BY bucket
                ORDER BY bucket ASC""",
            *params,
        )

    return {
        "interval": interval,
        "time_range": {
            "from": time_from.isoformat(),
            "to": time_to.isoformat(),
        },
        "data": [
            {
                "timestamp": row["bucket"].isoformat() if row["bucket"] else None,
                "count": row["count"],
            }
            for row in rows
        ],
    }

@router.get("/pipeline-health")
async def get_pipeline_health(user: CurrentUser = Depends(get_current_user)):
    """Get operational health metrics for the ingestion pipeline."""
    from app.services.metrics import metrics_manager
    
    snapshot = await metrics_manager.get_snapshot()
    
    pool = await get_pool()
    pg_metrics = {}
    if pool:
        try:
            async with pool.acquire() as conn:
                active_conns = await conn.fetchval(
                    "SELECT count(*) FROM pg_stat_activity WHERE state = 'active'"
                )
                db_size = await conn.fetchval(
                    "SELECT pg_database_size(current_database())"
                )
                
                rows_per_tenant_raw = await conn.fetch(
                    "SELECT schemaname as tenant, sum(n_tup_ins) as inserted "
                    "FROM pg_stat_user_tables "
                    "WHERE relname LIKE 'logs%' AND schemaname != 'public' "
                    "GROUP BY schemaname;"
                )
                rows_per_tenant = {r["tenant"]: r["inserted"] for r in rows_per_tenant_raw}
                
                pg_metrics = {
                    "active_connections": active_conns,
                    "database_size_bytes": db_size,
                    "rows_per_tenant": rows_per_tenant,
                }
        except Exception as e:
            logger.error(f"Failed to fetch postgres metrics: {e}")
            
    return {
        "fastapi": {
            "events_processed": snapshot.get("events_processed_total", 0),
            "events_inserted": snapshot.get("events_inserted_total", 0),
            "duplicates_skipped": snapshot.get("duplicates_skipped_total", 0),
            "normalization_failures": snapshot.get("normalization_failures_total", 0),
            "latency_ms": snapshot.get("insert_latency_ms_avg", 0),
            "batch_size": snapshot.get("batch_size_avg", 0),
        },
        "postgres": pg_metrics,
        "vector": {
            "events_in": snapshot.get("vector_events_in", 0),
            "events_out": snapshot.get("vector_events_out", 0),
            "errors": snapshot.get("vector_errors", 0),
        }
    }
