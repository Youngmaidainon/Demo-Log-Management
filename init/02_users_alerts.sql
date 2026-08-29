-- ============================================================
-- 02_users_alerts.sql — Users, alert rules, and triggered alerts
-- ============================================================

-- ──────────────────────────────────────────────────────────
-- Users table for AuthN/AuthZ
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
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
);

CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);
CREATE INDEX IF NOT EXISTS idx_users_tenant   ON users (tenant);

-- ──────────────────────────────────────────────────────────
-- Alert rules (configurable conditions)
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS alert_rules (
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
);

-- ──────────────────────────────────────────────────────────
-- Triggered alerts
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS alerts (
    id              SERIAL          PRIMARY KEY,
    rule_id         INTEGER         NOT NULL REFERENCES alert_rules(id) ON DELETE CASCADE,
    tenant          VARCHAR(64),
    severity        SMALLINT        DEFAULT 5,
    message         TEXT            NOT NULL,
    details         JSONB           DEFAULT '{}',
    is_read         BOOLEAN         NOT NULL DEFAULT FALSE,
    triggered_at    TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    read_at         TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_alerts_rule_id     ON alerts (rule_id);
CREATE INDEX IF NOT EXISTS idx_alerts_tenant      ON alerts (tenant);
CREATE INDEX IF NOT EXISTS idx_alerts_triggered   ON alerts (triggered_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_is_read     ON alerts (is_read);
