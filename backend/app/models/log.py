"""Pydantic models for normalized log events."""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CloudInfo(BaseModel):
    """Cloud-specific metadata."""
    account_id: Optional[str] = None
    region: Optional[str] = None
    service: Optional[str] = None


class LogEvent(BaseModel):
    """
    Centralized log event schema — matches schema_context.md exactly.
    Field names and structure MUST NOT be modified.
    """
    timestamp: datetime = Field(alias="@timestamp")
    tenant: str
    source: str  # firewall|crowdstrike|aws|m365|ad|api|network
    vendor: Optional[str] = None
    product: Optional[str] = None
    event_type: Optional[str] = None
    event_subtype: Optional[str] = None
    severity: int = Field(default=0, ge=0, le=10)
    action: Optional[str] = None  # allow|deny|create|delete|login|logout|alert
    src_ip: Optional[str] = None
    src_port: Optional[int] = None
    dst_ip: Optional[str] = None
    dst_port: Optional[int] = None
    protocol: Optional[str] = None
    user: Optional[str] = None
    host: Optional[str] = None
    process: Optional[str] = None
    url: Optional[str] = None
    http_method: Optional[str] = None
    status_code: Optional[int] = None
    rule_name: Optional[str] = None
    rule_id: Optional[str] = None
    cloud: Optional[CloudInfo] = None
    raw: Optional[dict] = None
    _tags: list[str] = Field(default_factory=list)

    model_config = {"populate_by_name": True}

