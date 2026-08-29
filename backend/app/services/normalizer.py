"""
Normalizer service — maps source-specific log formats to the centralized schema.

The centralized schema fields (from schema_context.md) MUST NOT be modified:
    @timestamp, tenant, source, vendor, product, event_type, event_subtype,
    severity, action, src_ip, src_port, dst_ip, dst_port, protocol,
    user, host, process, url, http_method, status_code,
    rule_name, rule_id, cloud, raw, _tags
"""

import hashlib
import json
import logging
import os
import socket
from datetime import datetime, timezone
from typing import Any

from app.services.threat_intel import enrich_threat_intel

logger = logging.getLogger(__name__)

# Map of allowed source types
VALID_SOURCES = {"firewall", "crowdstrike", "aws", "m365", "ad", "api", "network"}


def normalize_event(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """
    Normalize a raw log event into the centralized schema.
    Dispatches to source-specific normalizers based on the 'source' field.
    """
    source = raw_payload.get("source", "").lower()

    # Dispatch to source-specific normalizer
    normalizers = {
        "firewall": _normalize_firewall,
        "network": _normalize_network,
        "api": _normalize_api,
        "crowdstrike": _normalize_crowdstrike,
        "aws": _normalize_aws,
        "m365": _normalize_m365,
        "ad": _normalize_ad,
    }

    normalizer_fn = normalizers.get(source, _normalize_generic)
    normalized = normalizer_fn(raw_payload)

    # Ensure required fields exist
    normalized.setdefault("@timestamp", datetime.now(timezone.utc).isoformat())
    normalized.setdefault("tenant", raw_payload.get("tenant", "default"))
    normalized.setdefault("source", source if source in VALID_SOURCES else "api")
    normalized.setdefault("severity", 0)
    normalized.setdefault("raw", raw_payload)

    # Ensure @timestamp is valid RFC3339
    normalized["@timestamp"] = _ensure_rfc3339(normalized["@timestamp"])

    # Compute stable hash for idempotency BEFORE enrichment
    # This prevents transient DNS or GeoIP changes from breaking event dedup
    hash_payload = json.dumps(normalized, sort_keys=True, default=str)
    normalized["event_hash"] = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()

    # Enrich with GeoIP and RDNS
    src_ip = normalized.get("src_ip")
    if src_ip:
        geoip_data = enrich_geoip(src_ip)
        if geoip_data:
            normalized["geoip"] = geoip_data
            
        rdns = enrich_rdns(src_ip)
        if rdns:
            normalized["rdns"] = rdns
            
        ti = enrich_threat_intel(src_ip)
        if ti:
            normalized["threat_intel"] = ti
            normalized["severity"] = max(normalized.get("severity", 0), 8)

    return normalized


def _ensure_rfc3339(ts_value: Any) -> str:
    """Ensure timestamp is in RFC3339 format."""
    if isinstance(ts_value, datetime):
        return ts_value.isoformat()
    if isinstance(ts_value, str):
        try:
            # Try parsing common formats
            for fmt in [
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%S.%f%z",
                "%b %d %H:%M:%S",
            ]:
                try:
                    dt = datetime.strptime(ts_value, fmt)
                    if dt.year == 1900:  # Syslog without year
                        dt = dt.replace(year=datetime.now().year)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return dt.isoformat()
                except ValueError:
                    continue
            return ts_value  # Return as-is if no format matches
        except Exception:
            return datetime.now(timezone.utc).isoformat()
    return datetime.now(timezone.utc).isoformat()


_geoip_reader = None
_geoip_initialized = False

def enrich_geoip(ip: str) -> dict | None:
    """Enrich an IP address with GeoIP data."""
    global _geoip_reader, _geoip_initialized
    if not _geoip_initialized:
        _geoip_initialized = True
        try:
            import geoip2.database
            db_path = os.getenv("GEOIP_DB_PATH", "/app/data/GeoLite2-City.mmdb")
            if os.path.exists(db_path):
                _geoip_reader = geoip2.database.Reader(db_path)
            else:
                logger.warning(f"GeoIP database not found at {db_path}")
        except ImportError:
            logger.warning("geoip2 package not installed.")
        except Exception as e:
            logger.warning(f"Failed to initialize GeoIP reader: {e}")

    if not _geoip_reader or not ip:
        return None

    try:
        import geoip2.errors
        response = _geoip_reader.city(ip)
        return {
            "country": response.country.iso_code,
            "city": response.city.name,
            "latitude": response.location.latitude,
            "longitude": response.location.longitude,
        }
    except geoip2.errors.AddressNotFoundError:
        return None
    except ValueError:
        return None
    except Exception as e:
        logger.debug(f"GeoIP error for {ip}: {e}")
        return None


def enrich_rdns(ip: str) -> str | None:
    """Enrich an IP address with reverse DNS hostname."""
    if not ip:
        return None
    try:
        host, _, _ = socket.gethostbyaddr(ip)
        return host
    except Exception:
        return None


def _normalize_firewall(raw: dict) -> dict:
    """Normalize firewall/syslog events."""
    return {
        "@timestamp": raw.get("@timestamp", raw.get("timestamp")),
        "tenant": raw.get("tenant", "default"),
        "source": "firewall",
        "vendor": raw.get("vendor", "unknown"),
        "product": raw.get("product", "firewall"),
        "event_type": raw.get("event_type", "traffic"),
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", raw.get("priority", 5))),
        "action": raw.get("action", "unknown"),
        "src_ip": raw.get("src_ip", raw.get("src")),
        "src_port": _safe_int(raw.get("src_port", raw.get("spt"))),
        "dst_ip": raw.get("dst_ip", raw.get("dst")),
        "dst_port": _safe_int(raw.get("dst_port", raw.get("dpt"))),
        "protocol": raw.get("protocol", raw.get("proto")),
        "user": raw.get("user"),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "rule_name": raw.get("rule_name", raw.get("policy")),
        "rule_id": raw.get("rule_id"),
        "cloud": None,
        "raw": raw,
        "_tags": raw.get("_tags", ["firewall"]),
    }


def _normalize_network(raw: dict) -> dict:
    """Normalize network/router syslog events."""
    return {
        "@timestamp": raw.get("@timestamp", raw.get("timestamp")),
        "tenant": raw.get("tenant", "default"),
        "source": "network",
        "vendor": raw.get("vendor", "unknown"),
        "product": raw.get("product", "router"),
        "event_type": raw.get("event_type", raw.get("event", "network_event")),
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 3)),
        "action": raw.get("action"),
        "src_ip": raw.get("src_ip"),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user"),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": None,
        "raw": raw,
        "_tags": raw.get("_tags", ["network"]),
    }


def _normalize_api(raw: dict) -> dict:
    """Normalize HTTP API-pushed events."""
    # Determine event type to also map to action
    event_type = raw.get("event_type", "api_event")
    action = raw.get("action")
    if not action and "login" in event_type.lower():
        action = "login" if "failed" not in event_type.lower() else "deny"

    return {
        "@timestamp": raw.get("@timestamp", raw.get("timestamp")),
        "tenant": raw.get("tenant", "default"),
        "source": "api",
        "vendor": raw.get("vendor"),
        "product": raw.get("product"),
        "event_type": event_type,
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 5)),
        "action": action,
        "src_ip": raw.get("src_ip", raw.get("ip")),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user"),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "http_method": raw.get("http_method"),
        "status_code": _safe_int(raw.get("status_code")),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": None,
        "raw": raw,
        "_tags": raw.get("_tags", ["api"]),
    }


def _normalize_crowdstrike(raw: dict) -> dict:
    """Normalize CrowdStrike detection events."""
    return {
        "@timestamp": raw.get("@timestamp", raw.get("timestamp")),
        "tenant": raw.get("tenant", "default"),
        "source": "crowdstrike",
        "vendor": "CrowdStrike",
        "product": "Falcon",
        "event_type": raw.get("event_type", "detection"),
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 7)),
        "action": raw.get("action", "alert"),
        "src_ip": raw.get("src_ip", raw.get("ip")),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user", raw.get("userName")),
        "host": raw.get("host", raw.get("computerName")),
        "process": raw.get("process", raw.get("fileName")),
        "url": raw.get("url"),
        "rule_name": raw.get("rule_name", raw.get("detectName")),
        "rule_id": raw.get("rule_id", raw.get("detectId")),
        "cloud": None,
        "raw": raw,
        "_tags": raw.get("_tags", ["crowdstrike", "edr"]),
    }


def _normalize_aws(raw: dict) -> dict:
    """Normalize AWS CloudTrail events."""
    cloud_data = raw.get("cloud", {})
    if not isinstance(cloud_data, dict):
        cloud_data = {}

    # Extract from CloudTrail structure if present
    event_name = raw.get("event_type", raw.get("eventName", "aws_event"))
    user_identity = raw.get("userIdentity", {})

    return {
        "@timestamp": raw.get("@timestamp", raw.get("eventTime", raw.get("timestamp"))),
        "tenant": raw.get("tenant", "default"),
        "source": "aws",
        "vendor": "AWS",
        "product": cloud_data.get("service", raw.get("eventSource", "cloudtrail")),
        "event_type": event_name,
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 3)),
        "action": raw.get("action", _aws_action(event_name)),
        "src_ip": raw.get("src_ip", raw.get("sourceIPAddress")),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user", user_identity.get("userName")),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": {
            "account_id": cloud_data.get("account_id", raw.get("recipientAccountId")),
            "region": cloud_data.get("region", raw.get("awsRegion")),
            "service": cloud_data.get("service", raw.get("eventSource")),
        },
        "raw": raw.get("raw", raw),
        "_tags": raw.get("_tags", ["aws", "cloudtrail"]),
    }


def _normalize_m365(raw: dict) -> dict:
    """Normalize Microsoft 365 Unified Audit Log events."""
    return {
        "@timestamp": raw.get("@timestamp", raw.get("CreationTime", raw.get("timestamp"))),
        "tenant": raw.get("tenant", "default"),
        "source": "m365",
        "vendor": "Microsoft",
        "product": raw.get("workload", raw.get("Workload", "Office365")),
        "event_type": raw.get("event_type", raw.get("Operation", "m365_event")),
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 3)),
        "action": raw.get("action", _m365_action(raw.get("event_type", raw.get("Operation", "")))),
        "src_ip": raw.get("src_ip", raw.get("ip", raw.get("ClientIP"))),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user", raw.get("UserId")),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "http_method": raw.get("http_method"),
        "status_code": _safe_int(raw.get("status_code")),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": {"account_id": None, "region": None, "service": "Office365"},
        "raw": raw,
        "_tags": raw.get("_tags", ["m365", "office365"]),
    }


def _normalize_ad(raw: dict) -> dict:
    """Normalize Microsoft AD / Windows Security events."""
    event_id = raw.get("event_id", raw.get("EventID"))
    event_type = raw.get("event_type", _ad_event_type(event_id))

    return {
        "@timestamp": raw.get("@timestamp", raw.get("TimeCreated", raw.get("timestamp"))),
        "tenant": raw.get("tenant", "default"),
        "source": "ad",
        "vendor": "Microsoft",
        "product": "Windows Security",
        "event_type": event_type,
        "event_subtype": str(event_id) if event_id else None,
        "severity": _parse_severity(raw.get("severity", _ad_severity(event_id))),
        "action": raw.get("action", _ad_action(event_id)),
        "src_ip": raw.get("src_ip", raw.get("ip", raw.get("IpAddress"))),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user", raw.get("TargetUserName")),
        "host": raw.get("host", raw.get("Computer")),
        "process": raw.get("process", raw.get("ProcessName")),
        "url": raw.get("url"),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": None,
        "raw": raw,
        "_tags": raw.get("_tags", ["ad", "windows", f"eid_{event_id}" if event_id else "unknown"]),
    }


def _normalize_generic(raw: dict) -> dict:
    """Generic normalizer for unknown source types."""
    return {
        "@timestamp": raw.get("@timestamp", raw.get("timestamp")),
        "tenant": raw.get("tenant", "default"),
        "source": raw.get("source", "api"),
        "vendor": raw.get("vendor"),
        "product": raw.get("product"),
        "event_type": raw.get("event_type", "unknown"),
        "event_subtype": raw.get("event_subtype"),
        "severity": _parse_severity(raw.get("severity", 0)),
        "action": raw.get("action"),
        "src_ip": raw.get("src_ip", raw.get("ip")),
        "src_port": _safe_int(raw.get("src_port")),
        "dst_ip": raw.get("dst_ip"),
        "dst_port": _safe_int(raw.get("dst_port")),
        "protocol": raw.get("protocol"),
        "user": raw.get("user"),
        "host": raw.get("host"),
        "process": raw.get("process"),
        "url": raw.get("url"),
        "http_method": raw.get("http_method"),
        "status_code": _safe_int(raw.get("status_code")),
        "rule_name": raw.get("rule_name"),
        "rule_id": raw.get("rule_id"),
        "cloud": raw.get("cloud"),
        "raw": raw,
        "_tags": raw.get("_tags", []),
    }


# ──────────────────────────────────────────────────────────
# Helper functions
# ──────────────────────────────────────────────────────────

def _parse_severity(value: Any) -> int:
    """Parse severity to an integer 0-10."""
    try:
        s = int(value)
        return max(0, min(10, s))
    except (TypeError, ValueError):
        return 0


def _safe_int(value: Any) -> int | None:
    """Safely convert a value to int or return None."""
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _aws_action(event_name: str) -> str:
    """Map AWS event name to an action."""
    name = event_name.lower()
    if "create" in name or "put" in name:
        return "create"
    if "delete" in name or "remove" in name:
        return "delete"
    if "login" in name or "console" in name:
        return "login"
    return "allow"


def _m365_action(operation: str) -> str:
    """Map M365 operation to an action."""
    op = operation.lower()
    if "login" in op or "logon" in op:
        return "login"
    if "logout" in op or "logoff" in op:
        return "logout"
    if "create" in op:
        return "create"
    if "delete" in op:
        return "delete"
    return "allow"


def _ad_event_type(event_id: Any) -> str:
    """Map Windows Security Event ID to event type."""
    mapping = {
        4624: "LogonSuccess",
        4625: "LogonFailed",
        4634: "LogoffSuccess",
        4720: "UserCreated",
        4726: "UserDeleted",
        4740: "AccountLockout",
        4767: "AccountUnlocked",
    }
    try:
        return mapping.get(int(event_id), f"WindowsEvent_{event_id}")
    except (TypeError, ValueError):
        return "WindowsEvent_Unknown"


def _ad_action(event_id: Any) -> str:
    """Map Windows Security Event ID to action."""
    mapping = {
        4624: "login",
        4625: "deny",
        4634: "logout",
        4720: "create",
        4726: "delete",
        4740: "deny",
        4767: "allow",
    }
    try:
        return mapping.get(int(event_id), "allow")
    except (TypeError, ValueError):
        return "allow"


def _ad_severity(event_id: Any) -> int:
    """Map Windows Security Event ID to severity."""
    mapping = {
        4624: 2,
        4625: 7,
        4634: 1,
        4720: 5,
        4726: 6,
        4740: 8,
        4767: 4,
    }
    try:
        return mapping.get(int(event_id), 3)
    except (TypeError, ValueError):
        return 3
