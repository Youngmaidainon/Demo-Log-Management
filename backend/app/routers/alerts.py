"""Alerts router — alert rules management and triggered alerts."""

import logging
from datetime import datetime, timezone, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.database import get_pool, get_logs_table_expr
from app.models.alert import (
    SAFE_COLUMNS,
    AlertRuleCreate, 
    AlertRuleResponse, 
    AlertResponse, 
    AlertMarkRead,
    AlertRuleTestCreate,
    AlertRuleTestResponse,
    get_event_patterns,
    quote_column,
)
from app.middleware.auth import get_current_user, require_admin, get_tenant_filter, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/alerts", tags=["Alerting"])


# ──────────────────────────────────────────────────────────
# Triggered Alerts
# ──────────────────────────────────────────────────────────

@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    user: CurrentUser = Depends(get_current_user),
    tenant: Optional[str] = Query(None),
    is_read: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    """List triggered alerts with optional filters."""
    tenant_filter = get_tenant_filter(user)
    if tenant_filter:
        tenant = tenant_filter

    conditions = []
    params = []
    param_idx = 1

    if tenant:
        conditions.append(f"a.tenant = ${param_idx}")
        params.append(tenant)
        param_idx += 1

    if is_read is not None:
        conditions.append(f"a.is_read = ${param_idx}")
        params.append(is_read)
        param_idx += 1

    where = " AND ".join(conditions) if conditions else "TRUE"
    offset = (page - 1) * page_size

    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            f"""SELECT a.id, a.rule_id, r.name AS rule_name, a.tenant,
                       a.severity, a.message, a.details, a.is_read,
                       a.triggered_at, a.read_at
                FROM alerts a
                LEFT JOIN alert_rules r ON a.rule_id = r.id
                WHERE {where}
                ORDER BY a.triggered_at DESC
                LIMIT ${param_idx} OFFSET ${param_idx + 1}""",
            *params,
            page_size,
            offset,
        )

    import json
    results = []
    for row in rows:
        record = dict(row)
        for key in ("triggered_at", "read_at"):
            if isinstance(record.get(key), datetime):
                record[key] = record[key].isoformat()
                
        details = record.get("details")
        if isinstance(details, str):
            try:
                record["details"] = json.loads(details)
            except json.JSONDecodeError:
                record["details"] = {}

        results.append(AlertResponse(**record))

    return results


@router.patch("/{alert_id}")
async def update_alert(
    alert_id: int,
    body: AlertMarkRead,
    user: CurrentUser = Depends(get_current_user),
):
    """Mark an alert as read/unread."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        read_at = datetime.now(timezone.utc) if body.is_read else None
        result = await conn.execute(
            "UPDATE alerts SET is_read = $1, read_at = $2 WHERE id = $3",
            body.is_read,
            read_at,
            alert_id,
        )

    if result == "UPDATE 0":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    return {"status": "ok", "alert_id": alert_id, "is_read": body.is_read}


# ──────────────────────────────────────────────────────────
# Alert Rules
# ──────────────────────────────────────────────────────────

@router.get("/rules", response_model=list[AlertRuleResponse])
async def list_alert_rules(user: CurrentUser = Depends(get_current_user)):
    """List all alert rules."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """SELECT id, name, description, event_type, group_by_field,
                      window_minutes, threshold, severity, enabled, created_at
               FROM alert_rules ORDER BY id"""
        )

    return [AlertRuleResponse(**dict(row)) for row in rows]


@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_alert_rule(
    body: AlertRuleCreate,
    user: CurrentUser = Depends(require_admin),
):
    """Create a new alert rule (admin only)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """INSERT INTO alert_rules (name, description, event_type, group_by_field,
                                        window_minutes, threshold, severity, enabled, created_by)
               VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
               RETURNING id, name, description, event_type, group_by_field,
                         window_minutes, threshold, severity, enabled, created_at""",
            body.name,
            body.description,
            body.event_type,
            body.group_by_field,
            body.window_minutes,
            body.threshold,
            body.severity,
            body.enabled,
            user.user_id,
        )

    logger.info(f"Alert rule created: {body.name} by {user.username}")
    return AlertRuleResponse(**dict(row))


@router.post("/rules/test", response_model=AlertRuleTestResponse)
async def test_alert_rule(
    body: AlertRuleTestCreate,
    user: CurrentUser = Depends(require_admin),
):
    """Test an alert rule to see how many events it would match and if it would trigger."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(minutes=body.window_minutes)
        
        logs_table = await get_logs_table_expr(conn, None)
        
        event_type = body.event_type
        event_patterns = get_event_patterns(event_type)
            
        group_by = body.group_by_field
        col_name = quote_column(group_by)
        
        # Calculate matching events
        matching_query = f"""
            SELECT COUNT(*) 
            FROM {logs_table} 
            WHERE (event_type ILIKE $1 OR event_type ILIKE $2)
              AND timestamp >= $3 
              AND timestamp <= $4
        """
        matching_events = await conn.fetchval(
            matching_query,
            event_patterns[0],
            event_patterns[-1],
            window_start,
            now
        )
        
        # Calculate grouped events (not null)
        grouped_query = f"""
            SELECT COUNT(*) 
            FROM {logs_table} 
            WHERE (event_type ILIKE $1 OR event_type ILIKE $2)
              AND timestamp >= $3 
              AND timestamp <= $4
              AND {col_name} IS NOT NULL
        """
        grouped_events = await conn.fetchval(
            grouped_query,
            event_patterns[0],
            event_patterns[-1],
            window_start,
            now
        )
        
        ignored_events = matching_events - grouped_events
        ignored_percentage = int((ignored_events / matching_events) * 100) if matching_events > 0 else 0
        
        # Check if it would trigger
        trigger_query = f"""
            SELECT COUNT(*) AS event_count
            FROM {logs_table}
            WHERE (event_type ILIKE $1 OR event_type ILIKE $2)
              AND timestamp >= $3
              AND timestamp <= $4
              AND {col_name} IS NOT NULL
            GROUP BY {col_name}
            HAVING COUNT(*) >= $5
            LIMIT 1
        """
        trigger_row = await conn.fetchrow(
            trigger_query,
            event_patterns[0],
            event_patterns[-1],
            window_start,
            now,
            body.threshold
        )
        
        would_trigger = trigger_row is not None
        
        # Get top groups
        top_groups_query = f"""
            SELECT {col_name} AS group_value, COUNT(*) AS event_count
            FROM {logs_table}
            WHERE (event_type ILIKE $1 OR event_type ILIKE $2)
              AND timestamp >= $3
              AND timestamp <= $4
              AND {col_name} IS NOT NULL
            GROUP BY {col_name}
            ORDER BY event_count DESC
            LIMIT 5
        """
        top_groups_rows = await conn.fetch(
            top_groups_query,
            event_patterns[0],
            event_patterns[-1],
            window_start,
            now
        )
        top_groups = [{"group_value": str(r["group_value"]), "event_count": r["event_count"]} for r in top_groups_rows]
        
        warnings = []
        if ignored_percentage > 0:
            warnings.append({
                "code": "HIGH_NULL_RATE",
                "severity": "medium",
                "message": f"{ignored_percentage}% of matching events are ignored because {group_by} is NULL."
            })
            
        return AlertRuleTestResponse(
            matching_events=matching_events,
            grouped_events=grouped_events,
            ignored_events=ignored_events,
            ignored_percentage=ignored_percentage,
            would_trigger=would_trigger,
            threshold=body.threshold,
            top_groups=top_groups,
            warnings=warnings
        )


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert_rule(
    rule_id: int,
    user: CurrentUser = Depends(require_admin),
):
    """Delete an alert rule (admin only)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute("DELETE FROM alert_rules WHERE id = $1", rule_id)

    if result == "DELETE 0":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")


@router.patch("/rules/{rule_id}")
async def toggle_alert_rule(
    rule_id: int,
    enabled: bool = Query(...),
    user: CurrentUser = Depends(require_admin),
):
    """Enable or disable an alert rule (admin only)."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        result = await conn.execute(
            "UPDATE alert_rules SET enabled = $1, updated_at = NOW() WHERE id = $2",
            enabled,
            rule_id,
        )

    if result == "UPDATE 0":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")

    return {"status": "ok", "rule_id": rule_id, "enabled": enabled}
