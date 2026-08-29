-- ============================================================
-- 05_dlq.sql — Dead-Letter Queue (DLQ) Setup
-- ============================================================

-- Create DLQ table in the public schema to capture malformed events across all tenants
CREATE TABLE IF NOT EXISTS public.logs_dlq (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ,
    tenant VARCHAR(64) NOT NULL,
    source VARCHAR(32),
    payload JSONB NOT NULL,
    error_reason TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for operational monitoring
CREATE INDEX IF NOT EXISTS idx_logs_dlq_created_at ON public.logs_dlq (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_logs_dlq_tenant ON public.logs_dlq (tenant);
