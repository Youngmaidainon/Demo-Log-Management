-- ============================================================
-- 04_retention.sql — Partition management + cleanup for Multi-Tenant
-- ============================================================

-- ──────────────────────────────────────────────────────────
-- Function: Create daily partition for a given date for a specific schema
-- ──────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION create_daily_partition(target_date DATE, target_schema TEXT)
RETURNS VOID AS $$
DECLARE
    partition_name TEXT;
    start_date     DATE;
    end_date       DATE;
BEGIN
    partition_name := 'logs_' || TO_CHAR(target_date, 'YYYY_MM_DD');
    start_date     := target_date;
    end_date       := target_date + INTERVAL '1 day';

    -- Check if partition already exists in that schema
    IF NOT EXISTS (
        SELECT 1 FROM pg_class c
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE c.relname = partition_name
          AND n.nspname = target_schema
          AND c.relkind = 'r'
    ) THEN
        EXECUTE format(
            'CREATE TABLE %I.%I PARTITION OF %I.logs FOR VALUES FROM (%L) TO (%L)',
            target_schema,
            partition_name,
            target_schema,
            start_date,
            end_date
        );
        RAISE NOTICE 'Created partition: %.%', target_schema, partition_name;
    END IF;
END;
$$ LANGUAGE plpgsql;

-- ──────────────────────────────────────────────────────────
-- Function: Drop partitions older than N days across all schemas
-- ──────────────────────────────────────────────────────────
CREATE OR REPLACE FUNCTION drop_old_partitions(retention_days INTEGER DEFAULT 7)
RETURNS VOID AS $$
DECLARE
    r RECORD;
    cutoff_date DATE;
BEGIN
    cutoff_date := CURRENT_DATE - (retention_days || ' days')::INTERVAL;

    FOR r IN
        SELECT n.nspname AS schema_name, c.relname AS partition_name
        FROM pg_inherits i
        JOIN pg_class c ON c.oid = i.inhrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_class p ON p.oid = i.inhparent
        WHERE p.relname = 'logs'
          AND c.relname != 'logs_default'
    LOOP
        -- Extract date from partition name (format: logs_YYYY_MM_DD)
        IF r.partition_name ~ '^logs_\d{4}_\d{2}_\d{2}$' THEN
            IF TO_DATE(SUBSTRING(r.partition_name FROM 6), 'YYYY_MM_DD') < cutoff_date THEN
                EXECUTE format('DROP TABLE IF EXISTS %I.%I', r.schema_name, r.partition_name);
                RAISE NOTICE 'Dropped old partition: %.%', r.schema_name, r.partition_name;
            END IF;
        END IF;
    END LOOP;

    -- Cleanup logs_default explicitly
    FOR r IN SELECT nspname AS schema_name FROM pg_namespace WHERE nspname IN (SELECT name FROM tenants)
    LOOP
        EXECUTE format('DELETE FROM %I.logs_default WHERE timestamp < %L', r.schema_name, cutoff_date);
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- ──────────────────────────────────────────────────────────
-- Create partitions for the next 7 days + today for all tenants
-- ──────────────────────────────────────────────────────────
DO $$
DECLARE
    d DATE;
    t RECORD;
BEGIN
    FOR t IN SELECT name FROM tenants
    LOOP
        FOR d IN SELECT generate_series(
            CURRENT_DATE - INTERVAL '1 day',
            CURRENT_DATE + INTERVAL '7 days',
            '1 day'::INTERVAL
        )::DATE
        LOOP
            PERFORM create_daily_partition(d, t.name);
        END LOOP;
    END LOOP;
END $$;
