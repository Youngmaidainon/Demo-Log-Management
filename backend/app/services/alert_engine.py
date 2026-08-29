"""
Alert Engine — background job that evaluates alert rules periodically.

Runs every 60 seconds, checks all enabled rules, and creates alert records
when conditions are met.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone, timedelta
from app.database import get_pool, get_logs_table_expr
from app.models.alert import SAFE_COLUMNS, get_event_patterns, quote_column
from app.services.notifier import send_alert_notification

logger = logging.getLogger(__name__)

_rule_last_run = {}


async def evaluate_alert_rules():
    """
    Main alert evaluation loop. Called by APScheduler every minute.
    For each enabled rule:
    1. Query logs within the rule's time window
    2. Group by the rule's group_by_field
    3. If any group exceeds the threshold, create an alert
    """
    try:
        pool = await get_pool()
    except Exception as e:
        logger.error(f"Alert engine: cannot get DB pool: {e}")
        return


    async with pool.acquire() as conn:
        # Fetch all enabled rules
        rules = await conn.fetch(
            "SELECT * FROM alert_rules WHERE enabled = TRUE"
        )

    async def run_rule(rule_dict):
        try:
            async with pool.acquire() as conn_local:
                await _evaluate_rule(conn_local, rule_dict)
        except Exception as e:
            logger.error(f"Alert engine: error evaluating rule {rule_dict['id']} ({rule_dict['name']}): {e}")

    await asyncio.gather(*(run_rule(dict(rule)) for rule in rules))


async def _evaluate_rule(conn, rule: dict):
    """Evaluate a single alert rule against recent log data."""
    rule_id = rule["id"]
    event_type = rule["event_type"]
    group_by = rule["group_by_field"]
    window_minutes = rule["window_minutes"]
    threshold = rule["threshold"]

    # Calculate deterministic time window
    now = datetime.now(timezone.utc)
    if rule_id in _rule_last_run:
        window_start = _rule_last_run[rule_id]
    else:
        window_start = now - timedelta(minutes=window_minutes)
    
    _rule_last_run[rule_id] = now

    # Validate group_by field is a safe column name (defense-in-depth for DB-sourced data)
    if group_by not in SAFE_COLUMNS:
        logger.warning(f"Rule {rule_id}: invalid group_by field '{group_by}', skipping")
        return

    # Handle quoted column names
    col_name = quote_column(group_by)

    # Query for events matching the rule's event_type within the time window
    # Use ILIKE for event_type to support patterns like 'login_failed', 'LogonFailed', etc.
    logs_table = await get_logs_table_expr(conn, None)
    
    query = f"""
        SELECT tenant, {col_name} AS group_value, COUNT(*) AS event_count
        FROM {logs_table} AS logs
        WHERE (event_type ILIKE $1 OR event_type ILIKE $2)
          AND timestamp >= $3
          AND timestamp <= $4
          AND {col_name} IS NOT NULL
        GROUP BY tenant, {col_name}
        HAVING COUNT(*) >= $5
    """

    # Support multiple event type patterns for login failures
    event_patterns = get_event_patterns(event_type)

    rows = await conn.fetch(
        query,
        event_patterns[0],
        event_patterns[-1],
        window_start,
        now,
        threshold,
    )

    for row in rows:
        alert_tenant = row["tenant"]
        group_value = row["group_value"]
        event_count = row["event_count"]

        # Check if we already alerted for this recently (avoid duplicates within window)
        existing = await conn.fetchval(
            """SELECT COUNT(*) FROM alerts
               WHERE rule_id = $1
                 AND tenant = $2
                 AND details->>'group_value' = $3
                 AND triggered_at >= $4""",
            rule_id,
            alert_tenant,
            str(group_value),
            window_start,
        )

        if existing > 0:
            continue  # Already alerted within this window

        # Create the alert
        message = (
            f"Alert '{rule['name']}' triggered: {event_count} events matched condition '{event_type}' "
            f"grouped by {group_by}='{group_value}' within {window_minutes} minutes "
            f"(threshold: >{threshold})."
        )

        details = {
            "rule_name": rule["name"],
            "matching_condition": event_type,
            "aggregation_field": group_by,
            "group_value": str(group_value),
            "event_count": event_count,
            "evaluation_window_minutes": window_minutes,
            "threshold": threshold,
            # Legacy keys for backward compatibility
            "group_by_field": group_by,
            "event_type": event_type,
            "window_minutes": window_minutes,
        }

        await conn.execute(
            """INSERT INTO alerts (rule_id, tenant, severity, message, details, triggered_at)
               VALUES ($1, $2, $3, $4, $5, $6)""",
            rule_id,
            alert_tenant,
            rule["severity"],
            message,
            json.dumps(details),
            now,
        )

        logger.warning(f"🚨 Alert triggered: {message}")

        # Send notification
        await send_alert_notification(
            rule_name=rule["name"],
            message=message,
            severity=rule["severity"],
            details=details,
        )
