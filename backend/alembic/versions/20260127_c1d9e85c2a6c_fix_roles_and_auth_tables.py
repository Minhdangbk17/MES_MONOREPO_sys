"""Fix roles and auth tables

Revision ID: c1d9e85c2a6c
Revises: a1b2c3d4e5f6
Create Date: 2026-01-27 11:11:13.192957

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c1d9e85c2a6c'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: Chuyển đổi audit_logs từ Partitioned sang Normal Table."""
    
    # 1. Xóa các bảng con trước
    op.execute("DROP TABLE IF EXISTS audit_logs_y2026m01 CASCADE")
    op.execute("DROP TABLE IF EXISTS audit_logs_y2026m02 CASCADE")
    op.execute("DROP TABLE IF EXISTS audit_logs_y2026m03 CASCADE")

    # 2. Xóa bảng cha (Partitioned Table)
    # Chúng ta dùng lệnh SQL thuần để chắc chắn xóa sạch ràng buộc partition
    op.execute("DROP TABLE IF EXISTS audit_logs CASCADE")

    # 3. Tạo lại bảng audit_logs như một bảng thông thường (Flat Table)
    op.create_table(
        'audit_logs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column('action', sa.String(), nullable=False),
        sa.Column('table_name', sa.String(), nullable=True),
        sa.Column('record_id', sa.String(), nullable=True),
        sa.Column('old_values', sa.JSON(), nullable=True),
        sa.Column('new_values', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('request_id', sa.String(length=50), nullable=True),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.PrimaryKeyConstraint('id', name='audit_logs_pkey'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL')
    )

    # 4. Tạo lại các index cần thiết cho bảng mới
    op.create_index(op.f('ix_audit_logs_request_id'), 'audit_logs', ['request_id'], unique=False)

    # 5. Cập nhật bảng refresh_tokens (Giữ nguyên logic của bạn)
    op.alter_column('refresh_tokens', 'status',
               existing_type=sa.VARCHAR(length=20),
               nullable=False)
    
    # Xử lý index cho refresh_tokens
    op.execute("DROP INDEX IF EXISTS ix_refresh_tokens_token_hash")
    op.create_index(op.f('ix_refresh_tokens_token_hash'), 'refresh_tokens', ['token_hash'], unique=True)
    op.create_index(op.f('ix_refresh_tokens_user_id'), 'refresh_tokens', ['user_id'], unique=False)

    # 6. Dọn dẹp constraint của users (nếu tồn tại)
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_email_key")
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_username_key")

def downgrade() -> None:
    # Logic đảo ngược nếu cần thiết
    pass