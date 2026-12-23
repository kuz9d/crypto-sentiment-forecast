"""create users and predictions

Revision ID: 0001
Revises:
Create Date: 2026-12-22
"""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "predictions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("target_time", sa.DateTime(), nullable=False),
        sa.Column("last_close", sa.Float(), nullable=False),
        sa.Column("predicted_range_pct", sa.Float(), nullable=False),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("candles_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_predictions_model_version", "predictions", ["model_version"])
    op.create_index("ix_predictions_target_time", "predictions", ["target_time"])


def downgrade() -> None:
    op.drop_index("ix_predictions_target_time", table_name="predictions")
    op.drop_index("ix_predictions_model_version", table_name="predictions")
    op.drop_table("predictions")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
