"""Baseline migration

Revision ID: ec50556dc734
Revises: 
Create Date: 2026-06-19 10:44:18.316034

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ec50556dc734'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


import os

def upgrade() -> None:
    """Upgrade schema."""
    statements = [
        "CREATE EXTENSION IF NOT EXISTS pg_trgm;",
        
        """CREATE TABLE IF NOT EXISTS tenants (
            id          SERIAL PRIMARY KEY,
            name        VARCHAR(64) NOT NULL UNIQUE,
            created_at  TIMESTAMPTZ DEFAULT NOW()
        );""",
        
        """CREATE TABLE IF NOT EXISTS system_metrics (
            id          SERIAL PRIMARY KEY,
            timestamp   TIMESTAMPTZ DEFAULT NOW(),
            component   VARCHAR(64) NOT NULL,
            metrics     JSONB NOT NULL
        );""",
        
        "CREATE INDEX IF NOT EXISTS system_metrics_timestamp_idx ON system_metrics (timestamp DESC);",
        
        """CREATE OR REPLACE FUNCTION create_tenant_schema(tenant_name TEXT)
        RETURNS VOID AS $$
        BEGIN
            INSERT INTO tenants (name) VALUES (tenant_name) ON CONFLICT DO NOTHING;
            EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', tenant_name);
            EXECUTE format('
                CREATE TABLE IF NOT EXISTS %I.logs (
                    id          BIGSERIAL,
                    timestamp   TIMESTAMPTZ     NOT NULL,
                    tenant      VARCHAR(64)     NOT NULL,
                    source      VARCHAR(32),
                    event_type  VARCHAR(128),
                    event_subtype VARCHAR(128),
                    severity    SMALLINT        DEFAULT 0,
                    action      VARCHAR(32),
                    src_ip      VARCHAR(45),
                    src_port    INTEGER,
                    dst_ip      VARCHAR(45),
                    dst_port    INTEGER,
                    protocol    VARCHAR(16),
                    "user"      VARCHAR(256),
                    host        VARCHAR(256),
                    process     VARCHAR(256),
                    url         TEXT,
                    http_method VARCHAR(16),
                    status_code INTEGER,
                    rule_name   VARCHAR(256),
                    rule_id     VARCHAR(128),
                    vendor      VARCHAR(128),
                    product     VARCHAR(128),
                    cloud       JSONB,
                    raw         JSONB,
                    _tags       TEXT[]          DEFAULT ''{}'',
                    data        JSONB           NOT NULL DEFAULT ''{}'',
                    event_hash  VARCHAR(64),
                    created_at  TIMESTAMPTZ     DEFAULT NOW(),

                    PRIMARY KEY (id, timestamp),
                    UNIQUE (event_hash, timestamp)
                ) PARTITION BY RANGE (timestamp);
            ', tenant_name);

            EXECUTE format('CREATE TABLE IF NOT EXISTS %I.logs_default PARTITION OF %I.logs DEFAULT;', tenant_name, tenant_name);

            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_source ON %I.logs (source);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON %I.logs (timestamp DESC);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_event_type ON %I.logs (event_type);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_src_ip ON %I.logs (src_ip);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_user ON %I.logs ("user");', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_severity ON %I.logs (severity);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_action ON %I.logs (action);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_data_gin ON %I.logs USING GIN (data);', tenant_name);
            EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_tags_gin ON %I.logs USING GIN (_tags);', tenant_name);
        END;
        $$ LANGUAGE plpgsql;""",
        
        "SELECT create_tenant_schema('default');",
        
        """CREATE TABLE IF NOT EXISTS users (
            id          SERIAL          PRIMARY KEY,
            username    VARCHAR(128)    NOT NULL UNIQUE,
            password_hash TEXT          NOT NULL,
            role        VARCHAR(16)     NOT NULL DEFAULT 'viewer'
                                        CHECK (role IN ('admin', 'viewer')),
            tenant      VARCHAR(64)     NOT NULL DEFAULT '*',
            restricted_fields TEXT[]    DEFAULT '{}',
            is_active   BOOLEAN         NOT NULL DEFAULT TRUE,
            created_at  TIMESTAMPTZ     DEFAULT NOW(),
            updated_at  TIMESTAMPTZ     DEFAULT NOW()
        );""",
        
        "CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);",
        "CREATE INDEX IF NOT EXISTS idx_users_tenant   ON users (tenant);",
        
        """CREATE TABLE IF NOT EXISTS alert_rules (
            id              SERIAL          PRIMARY KEY,
            name            VARCHAR(256)    NOT NULL,
            description     TEXT,
            event_type      VARCHAR(128)    NOT NULL,
            group_by_field  VARCHAR(64)     NOT NULL DEFAULT 'src_ip',
            window_minutes  INTEGER         NOT NULL DEFAULT 5,
            threshold       INTEGER         NOT NULL DEFAULT 5,
            severity        SMALLINT        NOT NULL DEFAULT 8,
            enabled         BOOLEAN         NOT NULL DEFAULT TRUE,
            created_by      INTEGER         REFERENCES users(id),
            created_at      TIMESTAMPTZ     DEFAULT NOW(),
            updated_at      TIMESTAMPTZ     DEFAULT NOW()
        );""",
        
        """CREATE TABLE IF NOT EXISTS alerts (
            id              SERIAL          PRIMARY KEY,
            rule_id         INTEGER         NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE,
            tenant          VARCHAR(64),
            severity        SMALLINT        DEFAULT 5,
            message         TEXT            NOT NULL,
            details         JSONB           DEFAULT '{}',
            is_read         BOOLEAN         NOT NULL DEFAULT FALSE,
            triggered_at    TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
            read_at         TIMESTAMPTZ
        );""",
        
        "CREATE INDEX IF NOT EXISTS idx_alerts_rule_id     ON alerts (rule_id);",
        "CREATE INDEX IF NOT EXISTS idx_alerts_tenant      ON alerts (tenant);",
        "CREATE INDEX IF NOT EXISTS idx_alerts_triggered   ON alerts (triggered_at DESC);",
        "CREATE INDEX IF NOT EXISTS idx_alerts_is_read     ON alerts (is_read);"
    ]
    
    for stmt in statements:
        op.execute(stmt)


def downgrade() -> None:
    """Downgrade schema."""
    pass
