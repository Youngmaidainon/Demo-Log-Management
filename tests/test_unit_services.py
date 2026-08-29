"""
Unit tests for core services (Normalizer, Security utilities, Hash idempotency).
These run fast without requiring a live database.
"""

import pytest
from app.utils.security import hash_password, verify_password, create_access_token, decode_access_token
from app.services.normalizer import normalize_event


def test_password_hashing():
    pwd = "supersecretpassword"
    hashed = hash_password(pwd)
    assert hashed != pwd
    assert verify_password(pwd, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_jwt_token_creation_and_decoding():
    token = create_access_token(
        user_id=1,
        username="admin",
        role="admin",
        tenant="*",
        restricted_fields=["raw"],
    )
    assert isinstance(token, str)
    
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "1"
    assert payload["username"] == "admin"
    assert payload["role"] == "admin"
    assert payload["tenant"] == "*"
    assert payload["restricted_fields"] == ["raw"]


def test_normalize_firewall_event():
    raw = {
        "source": "firewall",
        "vendor": "fortinet",
        "product": "fortigate",
        "src_ip": "192.168.1.10",
        "dst_ip": "8.8.8.8",
        "src_port": 54321,
        "dst_port": 53,
        "protocol": "udp",
        "action": "deny",
        "severity": 4,
        "tenant": "demoA",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "firewall"
    assert normalized["src_ip"] == "192.168.1.10"
    assert normalized["dst_ip"] == "8.8.8.8"
    assert normalized["severity"] == 4
    assert normalized["action"] == "deny"
    assert normalized["tenant"] == "demoA"
    assert "event_hash" in normalized
    assert "@timestamp" in normalized


def test_normalize_crowdstrike_event():
    raw = {
        "source": "crowdstrike",
        "detectName": "CredentialDumping",
        "detectId": "det_123",
        "userName": "john.doe",
        "computerName": "WORKSTATION-01",
        "severity": 8,
        "tenant": "demoB",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "crowdstrike"
    assert normalized["vendor"] == "CrowdStrike"
    assert normalized["product"] == "Falcon"
    assert normalized["user"] == "john.doe"
    assert normalized["host"] == "WORKSTATION-01"
    assert normalized["rule_name"] == "CredentialDumping"
    assert normalized["severity"] == 8


def test_normalize_ad_event():
    raw = {
        "source": "ad",
        "EventID": 4625,
        "TargetUserName": "administrator",
        "IpAddress": "10.0.0.99",
        "tenant": "demoA",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "ad"
    assert normalized["event_type"] == "LogonFailed"
    assert normalized["action"] == "deny"
    assert normalized["severity"] == 7
    assert normalized["user"] == "administrator"
    assert normalized["src_ip"] == "10.0.0.99"


def test_normalize_aws_event():
    raw = {
        "source": "aws",
        "eventName": "ConsoleLogin",
        "sourceIPAddress": "203.0.113.1",
        "userIdentity": {"userName": "cloudadmin"},
        "cloud": {"region": "us-east-1", "service": "signin"},
        "tenant": "demoA",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "aws"
    assert normalized["event_type"] == "ConsoleLogin"
    assert normalized["action"] == "login"
    assert normalized["user"] == "cloudadmin"
    assert normalized["cloud"]["region"] == "us-east-1"


def test_normalize_m365_event():
    raw = {
        "source": "m365",
        "Operation": "UserLoggedIn",
        "UserId": "bob@example.com",
        "ClientIP": "198.51.100.22",
        "Workload": "AzureActiveDirectory",
        "tenant": "demoA",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "m365"
    assert normalized["event_type"] == "UserLoggedIn"
    assert normalized["user"] == "bob@example.com"
    assert normalized["src_ip"] == "198.51.100.22"
    assert normalized["product"] == "AzureActiveDirectory"


def test_normalize_api_event():
    raw = {
        "source": "api",
        "vendor": "custom_app",
        "event_type": "user_logout",
        "user": "alice",
        "src_ip": "10.0.0.1",
        "status_code": 200,
        "tenant": "demoB",
    }
    normalized = normalize_event(raw)
    assert normalized["source"] == "api"
    assert normalized["event_type"] == "user_logout"
    assert normalized["user"] == "alice"
    assert normalized["status_code"] == 200
    assert normalized["tenant"] == "demoB"


def test_severity_clamping():
    raw_high = {"source": "api", "severity": 99}
    raw_neg = {"source": "api", "severity": -5}
    assert normalize_event(raw_high)["severity"] == 10
    assert normalize_event(raw_neg)["severity"] == 0

