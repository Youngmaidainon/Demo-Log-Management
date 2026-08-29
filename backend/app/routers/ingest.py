"""Ingest router — receives log events via HTTP POST."""

import logging
from typing import Union, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.database import get_pool
from app.middleware.auth import get_current_user, CurrentUser

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/ingest", tags=["Ingestion"])


class LogEvent(BaseModel):
    tenant: str = "default"
    source: str = "network"
    event_type: str | None = None
    severity: int | str = 0
    raw: Dict[str, Any] | str | None = {}
    
    model_config = {"extra": "allow"}


from app.routers.vector_ingest import _insert_events_batch, normalize_events_batch


@router.post("", status_code=status.HTTP_201_CREATED)
async def ingest_logs(
    payload: Union[LogEvent, List[LogEvent]], 
    user: CurrentUser = Depends(get_current_user)
):
    """
    Receive one or more log events via HTTP POST.

    Accepts:
    - A single JSON object (one event)
    - A JSON array (batch of events)

    Each event is normalized to the centralized schema before storage.
    """
    events = payload if isinstance(payload, list) else [payload]
    events_dicts = [e.model_dump(exclude_unset=True) for e in events]

    if not events_dicts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Empty payload",
        )

    # Enforce tenant isolation
    for e in events_dicts:
        payload_tenant = e.get("tenant", "default")
        if user.role != "admin" and payload_tenant != user.tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Cannot ingest into tenant '{payload_tenant}'. Restricted to '{user.tenant}'."
            )
        if user.role != "admin":
            e["tenant"] = user.tenant

    pool = await get_pool()
    inserted = 0
    normalized_events, errors = normalize_events_batch(events_dicts, label="API event")

    if normalized_events:
        async with pool.acquire() as conn:
            try:
                inserted, skipped = await _insert_events_batch(conn, normalized_events)
            except Exception as e:
                logger.error(f"API batch insertion failed: {e}")
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Database insertion failed"
                )

    logger.info(f"Ingested {inserted}/{len(events_dicts)} events (user={user.username})")

    return {
        "status": "ok",
        "ingested": inserted,
        "total": len(events_dicts),
        "errors": errors if errors else None,
    }
