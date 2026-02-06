"""create_refresh_tokens_table
Revision ID: a1b2c3d4e5f6
Revises: 015e9b2b9850
Create Date: 2026-01-26
"""
from alembic import op
import sqlalchemy as sa

revision = 'a1b2c3d4e5f6'
down_revision = '015e9b2b9850' # Nối tiếp sau file thêm cột bảo mật

def upgrade():
    op.create_table(
        'refresh_tokens',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('token_hash', sa.String(length=512), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='active'),
        sa.Column('family_id', sa.UUID(), nullable=False),
        sa.Column('ip_address', sa.String(length=45), nullable=True),
        sa.Column('user_agent', sa.String(), nullable=True),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    # Index để tìm kiếm token nhanh hơn khi Refresh
    op.create_index('ix_refresh_tokens_token_hash', 'refresh_tokens', ['token_hash'])
    op.create_index('ix_refresh_tokens_family_id', 'refresh_tokens', ['family_id'])

def downgrade():
    op.drop_table('refresh_tokens')