"""Add nullable Supabase Auth UUID mapping to local users.

Revision ID: 20261113_01
Revises:
Create Date: 2026-11-13
"""
from alembic import op
import sqlalchemy as sa


revision = "20261113_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("user") as batch_op:
        batch_op.add_column(sa.Column("supabase_auth_id", sa.Uuid(as_uuid=True), nullable=True))
        batch_op.create_index("ix_user_supabase_auth_id", ["supabase_auth_id"], unique=True)


def downgrade():
    with op.batch_alter_table("user") as batch_op:
        batch_op.drop_index("ix_user_supabase_auth_id")
        batch_op.drop_column("supabase_auth_id")
