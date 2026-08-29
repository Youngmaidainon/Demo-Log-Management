"""Pydantic models for alert rules and triggered alerts."""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime

SAFE_COLUMNS = {"src_ip", "dst_ip", "user", "host", "tenant", "source", "action"}


def _validate_group_by(v: str) -> str:
    """Shared validator for group_by_field across alert models."""
    if v not in SAFE_COLUMNS:
        raise ValueError(f"group_by_field must be one of: {', '.join(sorted(SAFE_COLUMNS))}")
    return v

class AlertRuleCreate(BaseModel):
    """Create alert rule request body."""
    name: str = Field(min_length=1, max_length=256)
    description: Optional[str] = None
    event_type: str = Field(min_length=1, max_length=128)
    group_by_field: str = Field(default="src_ip", max_length=64)
    window_minutes: int = Field(default=5, ge=1, le=60)
    threshold: int = Field(default=5, ge=1, le=10000)
    severity: int = Field(default=8, ge=0, le=10)
    enabled: bool = True

    @field_validator("group_by_field")
    @classmethod
    def validate_group_by_field(cls, v: str) -> str:
        return _validate_group_by(v)

class AlertRuleTestCreate(BaseModel):
    """Request body for testing an alert rule."""
    event_type: str = Field(min_length=1, max_length=128)
    group_by_field: str = Field(default="src_ip", max_length=64)
    window_minutes: int = Field(default=5, ge=1, le=60)
    threshold: int = Field(default=5, ge=1, le=10000)

    @field_validator("group_by_field")
    @classmethod
    def validate_group_by_field(cls, v: str) -> str:
        return _validate_group_by(v)

class AlertRuleTestResponse(BaseModel):
    """Response body for testing an alert rule."""
    matching_events: int
    grouped_events: int
    ignored_events: int
    ignored_percentage: int
    would_trigger: bool
    threshold: int
    top_groups: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[Dict[str, str]] = Field(default_factory=list)

class AlertRuleResponse(BaseModel):
    """Alert rule response."""
    id: int
    name: str
    description: Optional[str] = None
    event_type: str
    group_by_field: str
    window_minutes: int
    threshold: int
    severity: int
    enabled: bool
    created_at: Optional[datetime] = None

class AlertResponse(BaseModel):
    """Triggered alert response."""
    id: int
    rule_id: int
    rule_name: Optional[str] = None
    tenant: Optional[str] = None
    severity: int
    message: str
    details: Optional[dict] = None
    is_read: bool
    triggered_at: datetime
    read_at: Optional[datetime] = None

class AlertMarkRead(BaseModel):
    """Request body for marking alert as read."""
    is_read: bool = True


# ──────────────────────────────────────────────────────────
# Shared alert utilities (used by routers/alerts.py and services/alert_engine.py)
# ──────────────────────────────────────────────────────────

def get_event_patterns(event_type: str) -> list[str]:
    """Expand an event_type string into a list of ILIKE patterns.

    For example, 'login_failed' also matches the Windows AD equivalent
    'LogonFailed', so both patterns are returned.
    """
    patterns = [event_type]
    if "login_failed" in event_type.lower():
        patterns.append("LogonFailed")  # Windows AD equivalent
    return patterns


def quote_column(col: str) -> str:
    """Quote a column name if it is a reserved SQL keyword."""
    return f'"{col}"' if col == "user" else col
