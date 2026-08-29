-- ============================================================
-- 01_schema.sql — Multi-tenant schema setup
-- ============================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- ──────────────────────────────────────────────────────────
-- Tenants configuration
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS tenants (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(64) NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- ──────────────────────────────────────────────────────────
-- System Metrics
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS system_metrics (
    id          SERIAL PRIMARY KEY,
    timestamp   TIMESTAMPTZ DEFAULT NOW(),
    component   VARCHAR(64) NOT NULL,
    metrics     JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS system_metrics_timestamp_idx ON system_metrics (timestamp DESC);

-- ──────────────────────────────────────────────────────────
-- Function: Create Tenant Schema and Tables
-- ──────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION create_tenant_schema(tenant_name TEXT)
RETURNS VOID AS $$
BEGIN
    -- Insert tenant record
    INSERT INTO tenants (name) VALUES (tenant_name) ON CONFLICT DO NOTHING;

    -- Create schema
    EXECUTE format('CREATE SCHEMA IF NOT EXISTS %I', tenant_name);

    -- Create logs table in tenant schema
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

    -- Create default partition
    EXECUTE format('CREATE TABLE IF NOT EXISTS %I.logs_default PARTITION OF %I.logs DEFAULT;', tenant_name, tenant_name);

    -- Indexes
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_source ON %I.logs (source);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_timestamp ON %I.logs (timestamp DESC);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_event_type ON %I.logs (event_type);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_src_ip ON %I.logs (src_ip);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_user ON %I.logs ("user");', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_severity ON %I.logs (severity);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_action ON %I.logs (action);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_data_trgm ON %I.logs USING GIN ((data::text) gin_trgm_ops);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_data_gin ON %I.logs USING GIN (data jsonb_path_ops);', tenant_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS idx_logs_tags_gin ON %I.logs USING GIN (_tags);', tenant_name);
END;
$$ LANGUAGE plpgsql;

-- ──────────────────────────────────────────────────────────
-- Create default schemas
-- ──────────────────────────────────────────────────────────
SELECT create_tenant_schema('default');
