"""init_audit_partition

Revision ID: 38282cd28260
Revises: None
Create Date: 2026-01-26
"""
from alembic import op
import sqlalchemy as sa
from datetime import datetime
from dateutil.relativedelta import relativedelta

revision = '38282cd28260'
down_revision = None

def upgrade():
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE")

    op.execute("""
        CREATE TABLE audit_logs (
            id UUID NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE NOT NULL,
            user_id UUID,
            action VARCHAR NOT NULL,
            table_name VARCHAR,
            record_id VARCHAR,
            old_values JSONB,
            new_values JSONB,
            ip_address VARCHAR(45),
            user_agent TEXT,
            request_id VARCHAR(50),
            PRIMARY KEY (id, created_at)
        ) PARTITION BY RANGE (created_at);
    """)

    op.execute("CREATE INDEX idx_audit_created_at ON audit_logs USING BRIN (created_at)")
    op.execute("CREATE INDEX idx_audit_user_id ON audit_logs (user_id)")
    op.execute("CREATE INDEX idx_audit_request_id ON audit_logs (request_id)")

    # Các Function và Trigger bảo vệ tính bất biến của dữ liệu
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'Dữ liệu Audit Log là bất biến và không thể chỉnh sửa hoặc xóa.';
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trg_protect_audit_logs
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW EXECUTE FUNCTION prevent_audit_modification();
    """)

    # Function quản lý Partition tự động
    op.execute("""
        CREATE OR REPLACE FUNCTION create_audit_partition_if_not_exists(target_date TIMESTAMP WITH TIME ZONE)
        RETURNS TEXT AS $$
        DECLARE
            start_date TIMESTAMP WITH TIME ZONE;
            end_date TIMESTAMP WITH TIME ZONE;
            partition_name TEXT;
        BEGIN
            start_date := date_trunc('month', target_date);
            end_date := start_date + interval '1 month';
            partition_name := 'audit_logs_y' || to_char(start_date, 'YYYY') || 'm' || to_char(start_date, 'MM');

            IF NOT EXISTS (SELECT 1 FROM pg_tables WHERE tablename = partition_name) THEN
                EXECUTE format('CREATE TABLE %I PARTITION OF audit_logs FOR VALUES FROM (%L) TO (%L)', 
                               partition_name, start_date, end_date);
                RETURN 'Created partition: ' || partition_name;
            END IF;
            
            RETURN 'Partition already exists: ' || partition_name;
        END;
        $$ LANGUAGE plpgsql;
    """)

    now = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    for i in range(3):
        start_date = now + relativedelta(months=i)
        start_str = start_date.strftime('%Y-%m-%d %H:%M:%S%z')
        op.execute(f"SELECT create_audit_partition_if_not_exists('{start_str}');")

def downgrade():
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE")