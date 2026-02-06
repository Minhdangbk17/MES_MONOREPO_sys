"""add_user_preferences
Revision ID: 9f8e7d6c5b4a
Revises: 14eec55bc915
Create Date: 2026-01-26
"""
from alembic import op
import sqlalchemy as sa

revision = '9f8e7d6c5b4a'
down_revision = '14eec55bc915' 

def upgrade():
    op.create_table(
        'user_preferences',
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('theme', sa.String(), server_default='light'),
        sa.Column('language', sa.String(), server_default='vi'),
        sa.Column('sidebar_collapsed', sa.Boolean(), server_default='false'),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id')
    )

def downgrade():
    op.drop_table('user_preferences')