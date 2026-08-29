"""Vector Ingest router — receives batched log events from Vector."""

import json
import logging
import re
import asyncpg
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request, Header
from fastapi.responses import JSONResponse
from app.database import get_pool
from app.config import settings
from app.services.normalizer import normalize_event

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ingest", tags=["Ingestion"])


async def _verify_vector_token(x_vector_token: str = Header(None)):
    """Verify the shared secret token from Vector."""
    if not x_vector_token or x_vector_token != settings.vector_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Vector-Token",
        )


def normalize_events_batch(
    raw_events: list[dict], label: str = "event"
) -> tuple[list[dict], list[dict]]:
    """Normalize a batch of raw events into the centralized schema.

    Returns:
        (normalized_events, errors) — where errors is a list of
        {"index": i, "error": str} for events that failed normalization.
    """
    normalized = []
    errors = []
    for i, raw_event in enumerate(raw_events):
        try:
            n = normalize_event(raw_event)
            n["_original_raw"] = raw_event
            normalized.append(n)
        except Exception as e:
            logger.error(f"Failed to normalize {label} {i}: {e}")
            errors.append({"index": i, "error": str(e)})
    return normalized, errors


async def _insert_events_batch(conn, events: list[dict]) -> tuple[int, int]:
    """Insert a batch of normalized events, grouping by tenant. Returns (inserted, skipped)."""
    tenant_groups = {}
    for event in events:
        tenant = event.get("tenant", "default")
        if not isinstance(tenant, str) or not re.match(r"^[a-zA-Z0-9_-]+$", tenant):
            tenant = "default"
        tenant_groups.setdefault(tenant, []).append(event)

    total_inserted = 0
    total_skipped = 0

    for tenant, tenant_events in tenant_groups.items():
        batch_rows = []
        for event in tenant_events:
            ts = event.get("@timestamp")
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                except ValueError:
                    ts = datetime.now(timezone.utc)
            elif not isinstance(ts, datetime):
                ts = datetime.now(timezone.utc)

            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)

            cloud_json = json.dumps(event.get("cloud")) if event.get("cloud") else None
            raw_json = json.dumps(event.get("raw", {}))
            data_json = json.dumps(event)
            tags = event.get("_tags", [])

            row = (
                ts, tenant, event.get("source"), event.get("event_type"),
                event.get("event_subtype"), event.get("severity", 0), event.get("action"),
                event.get("src_ip"), event.get("src_port"), event.get("dst_ip"),
                event.get("dst_port"), event.get("protocol"), event.get("user"),
                event.get("host"), event.get("process"), event.get("url"),
                event.get("http_method"), event.get("status_code"), event.get("rule_name"),
                event.get("rule_id"), event.get("vendor"), event.get("product"),
                cloud_json, raw_json, tags, data_json, event.get("event_hash")
            )
            batch_rows.append(row)

        if not batch_rows:
            continue

        query = f"""
            INSERT INTO "{tenant}".logs (
                timestamp, tenant, source, event_type, event_subtype,
                severity, action, src_ip, src_port, dst_ip, dst_port,
                protocol, "user", host, process, url, http_method,
                status_code, rule_name, rule_id, vendor, product,
                cloud, raw, _tags, data, event_hash
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10,
                $11, $12, $13, $14, $15, $16, $17, $18,
                $19, $20, $21, $22, $23, $24, $25, $26, $27
            )
            ON CONFLICT (event_hash, timestamp) DO NOTHING
        """

        try:
            # OPTIMISTIC BULK INSERT
            await conn.executemany(query, batch_rows)
            total_inserted += len(batch_rows)
        except asyncpg.exceptions.UndefinedTableError as e:
            logger.warning(f"Tenant not provisioned: {tenant}. Sending batch to DLQ.")
            for event, row in zip(tenant_events, batch_rows):
                try:
                    await conn.execute(
                        "INSERT INTO public.logs_dlq (timestamp, tenant, source, payload, error_reason) VALUES ($1, $2, $3, $4, $5)",
                        row[0], tenant, event.get("source"), json.dumps(event.get("_original_raw", event)), str(e)
                    )
                except Exception as dlq_e:
                    logger.error(f"CRITICAL: Failed to write to DLQ: {dlq_e}")
                total_skipped += 1
        except Exception as batch_err:
            logger.warning(f"Bulk insert failed for tenant {tenant}, falling back to row-by-row: {batch_err}")
            # FALLBACK
            for event, row in zip(tenant_events, batch_rows):
                try:
                    await conn.execute(query, *row)
                    total_inserted += 1
                except Exception as row_err:
                    logger.error(f"Row insert failed: {row_err}. Sending to DLQ.")
                    try:
                        await conn.execute(
                            "INSERT INTO public.logs_dlq (timestamp, tenant, source, payload, error_reason) VALUES ($1, $2, $3, $4, $5)",
                            row[0], tenant, event.get("source"), json.dumps(event.get("_original_raw", event)), str(row_err)
                        )
                    except Exception as dlq_e:
                        logger.error(f"CRITICAL: Failed to write to DLQ: {dlq_e}")
                    total_skipped += 1

    return total_inserted, total_skipped


@router.post("/vector", status_code=status.HTTP_200_OK, dependencies=[Depends(_verify_vector_token)])
async def vector_ingest(request: Request):
    """
    Receive batched log events from Vector via HTTP POST.
    Unauthenticated externally, requires X-Vector-Token.
    """
    from app.services.metrics import metrics_manager
    import time
    
    start_time = time.perf_counter()
    
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        )

    events = body if isinstance(body, list) else [body]

    if not events:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty payload",
        )

    pool = await get_pool()
    normalized_events, errors = normalize_events_batch(events, label="Vector event")

    inserted = 0
    skipped = 0
    if normalized_events:
        try:
            async with pool.acquire() as conn:
                inserted, skipped = await _insert_events_batch(conn, normalized_events)
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Vector batch insertion failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Database insertion failed"
            )

    latency_ms = (time.perf_counter() - start_time) * 1000
    
    await metrics_manager.record_batch(
        processed=len(events),
        inserted=inserted,
        skipped=skipped,
        failures=len(errors),
        latency_ms=latency_ms
    )

    logger.info(f"Vector Ingest: processed {len(normalized_events)} events, {inserted} inserted, {skipped} duplicates, {len(errors)} errors")

    response_status = status.HTTP_200_OK if not errors else status.HTTP_207_MULTI_STATUS

    return JSONResponse(
        status_code=response_status,
        content={
            "status": "ok" if not errors else "partial_success",
            "ingested": inserted,
            "skipped": skipped,
            "total": len(events),
            "errors": errors if errors else None,
        }
    )

@router.post("/metrics/vector", status_code=status.HTTP_200_OK, dependencies=[Depends(_verify_vector_token)])
async def vector_metrics_ingest(request: Request):
    """Receive internal metrics from Vector."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        )
        
    events = body if isinstance(body, list) else [body]
    
    from app.services.metrics import metrics_manager
    await metrics_manager.update_vector_metrics(events)
    return {"status": "ok"}
