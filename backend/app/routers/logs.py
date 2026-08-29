"""Logs router — search and explore log events."""

import json
import logging
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.database import get_pool, get_logs_table_expr
from app.middleware.auth import get_current_user, get_tenant_filter, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/logs", tags=["Log Search"])


@router.get("")
async def search_logs(
    user: CurrentUser = Depends(get_current_user),
    tenant: Optional[str] = Query(None, description="Filter by tenant"),
    source: Optional[str] = Query(None, description="Filter by source"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    src_ip: Optional[str] = Query(None, description="Filter by source IP"),
    dst_ip: Optional[str] = Query(None, description="Filter by destination IP"),
    search_user: Optional[str] = Query(None, alias="user", description="Filter by user"),
    host: Optional[str] = Query(None, description="Filter by host"),
    action: Optional[str] = Query(None, description="Filter by action"),
    severity_min: Optional[int] = Query(None, ge=0, le=10, description="Minimum severity"),
    severity_max: Optional[int] = Query(None, ge=0, le=10, description="Maximum severity"),
    q: Optional[str] = Query(None, description="Full-text search in raw data"),
    time_from: Optional[datetime] = Query(None, alias="from", description="Start time (ISO 8601)"),
    time_to: Optional[datetime] = Query(None, alias="to", description="End time (ISO 8601)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=500, description="Results per page"),
):
    """
    Search logs with multi-field filtering and pagination.
    Tenant isolation is automatically enforced for Viewer users.
    """
    # Enforce tenant isolation
    tenant_filter = get_tenant_filter(user)
    if tenant_filter:
        tenant = tenant_filter  # Override any user-supplied tenant

    # Build dynamic query
    conditions = []
    params = []
    param_idx = 1

    if tenant:
        conditions.append(f"tenant = ${param_idx}")
        params.append(tenant)
        param_idx += 1

    if source:
        conditions.append(f"source = ${param_idx}")
        params.append(source)
        param_idx += 1

    if event_type:
        conditions.append(f"event_type = ${param_idx}")
        params.append(event_type)
        param_idx += 1

    if src_ip:
        conditions.append(f"src_ip = ${param_idx}")
        params.append(src_ip)
        param_idx += 1

    if dst_ip:
        conditions.append(f"dst_ip = ${param_idx}")
        params.append(dst_ip)
        param_idx += 1

    if search_user:
        conditions.append(f"\"user\" ILIKE ${param_idx}")
        params.append(f"%{search_user}%")
        param_idx += 1

    if host:
        conditions.append(f"host ILIKE ${param_idx}")
        params.append(f"%{host}%")
        param_idx += 1

    if action:
        conditions.append(f"action = ${param_idx}")
        params.append(action)
        param_idx += 1

    if severity_min is not None:
        conditions.append(f"severity >= ${param_idx}")
        params.append(severity_min)
        param_idx += 1

    if severity_max is not None:
        conditions.append(f"severity <= ${param_idx}")
        params.append(severity_max)
        param_idx += 1

    if time_from:
        conditions.append(f"timestamp >= ${param_idx}")
        params.append(time_from)
        param_idx += 1

    if time_to:
        conditions.append(f"timestamp <= ${param_idx}")
        params.append(time_to)
        param_idx += 1

    if q:
        conditions.append(f"data::text ILIKE ${param_idx}")
        params.append(f"%{q}%")
        param_idx += 1

    where_clause = " AND ".join(conditions) if conditions else "TRUE"
    offset = (page - 1) * page_size

    pool = await get_pool()
    async with pool.acquire() as conn:
        logs_table = await get_logs_table_expr(conn, tenant_filter)

        # Get total count
        count_query = f"SELECT COUNT(*) FROM {logs_table} AS logs WHERE {where_clause}"
        total = await conn.fetchval(count_query, *params)

        # Get paginated results
        data_query = f"""
            SELECT id, timestamp, tenant, source, event_type, event_subtype,
                   severity, action, src_ip, src_port, dst_ip, dst_port,
                   protocol, "user", host, process, url, http_method,
                   status_code, rule_name, rule_id, vendor, product,
                   cloud, raw, _tags, created_at
            FROM {logs_table} AS logs
            WHERE {where_clause}
            ORDER BY timestamp DESC
            LIMIT ${param_idx} OFFSET ${param_idx + 1}
        """
        rows = await conn.fetch(data_query, *params, page_size, offset)

    results = []
    for row in rows:
        record = dict(row)
        # Convert datetime objects to ISO format for JSON serialization
        for key in ("timestamp", "created_at"):
            if isinstance(record.get(key), datetime):
                record[key] = record[key].isoformat()
        # Parse JSONB fields
        if record.get("cloud") and isinstance(record["cloud"], str):
            record["cloud"] = json.loads(record["cloud"])
        if record.get("raw") and isinstance(record["raw"], str):
            record["raw"] = json.loads(record["raw"])

        # Enforce Field-Level RBAC
        for restricted_field in user.restricted_fields:
            if restricted_field in record:
                del record[restricted_field]

        results.append(record)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "results": results,
    }
