"""add partition management

Revision ID: fdf438e2959a
Revises: 0002_add_partition_management
Create Date: 2026-06-19 17:24:09.334902

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fdf438e2959a'
down_revision: Union[str, Sequence[str], None] = 'ec50556dc734'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Function to create a daily partition for a specific tenant
    op.execute("""
    CREATE OR REPLACE FUNCTION create_daily_partition(target_date DATE, tenant_name TEXT)
    RETURNS VOID AS $$
    DECLARE
        partition_name TEXT;
        start_ts TEXT;
        end_ts TEXT;
    BEGIN
        partition_name := format('%I.logs_%s', tenant_name, to_char(target_date, 'YYYY_MM_DD'));
        start_ts := to_char(target_date, 'YYYY-MM-DD 00:00:00+00');
        end_ts := to_char(target_date + interval '1 day', 'YYYY-MM-DD 00:00:00+00');

        IF NOT EXISTS (
            SELECT 1
            FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relname = 'logs_' || to_char(target_date, 'YYYY_MM_DD')
              AND n.nspname = tenant_name
        ) THEN
            EXECUTE format(
                'CREATE TABLE IF NOT EXISTS %s PARTITION OF %I.logs FOR VALUES FROM (%L) TO (%L);',
                partition_name, tenant_name, start_ts, end_ts
            );
        END IF;
    END;
    $$ LANGUAGE plpgsql;
    """)

    # 2. Function to drop old partitions globally
    op.execute("""
    CREATE OR REPLACE FUNCTION drop_old_partitions(retention_days INTEGER)
    RETURNS VOID AS $$
    DECLARE
        part_record RECORD;
        cutoff_date DATE;
    BEGIN
        cutoff_date := CURRENT_DATE - retention_days;

        FOR part_record IN
            SELECT n.nspname AS schema_name, c.relname AS table_name
            FROM pg_class c
            JOIN pg_inherits i ON c.oid = i.inhrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind = 'r'
              AND c.relname ~ '^logs_\\d{4}_\\d{2}_\\d{2}$'
        LOOP
            -- Extract date from table name (e.g. logs_2024_01_01)
            IF to_date(substring(part_record.table_name from 6), 'YYYY_MM_DD') < cutoff_date THEN
                EXECUTE format('DROP TABLE IF EXISTS %I.%I CASCADE', part_record.schema_name, part_record.table_name);
            END IF;
        END LOOP;
    END;
    $$ LANGUAGE plpgsql;
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS create_daily_partition(DATE, TEXT);")
    op.execute("DROP FUNCTION IF EXISTS drop_old_partitions(INTEGER);")
