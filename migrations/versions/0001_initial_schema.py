"""Initial schema for users and observations.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-01
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "observations",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("modality", sa.String(length=32), nullable=False),
        sa.Column("image_path", sa.String(length=512), nullable=True),
        sa.Column("audio_path", sa.String(length=512), nullable=True),
        sa.Column("video_path", sa.String(length=512), nullable=True),
        sa.Column("context_json", sa.JSON(), nullable=False),
        sa.Column("merlin_suggestion_json", sa.JSON(), nullable=True),
        sa.Column("candidates_json", sa.JSON(), nullable=False),
        sa.Column("overall_uncertainty", sa.String(length=32), nullable=False),
        sa.Column("overall_uncertainty_reasons_json", sa.JSON(), nullable=False),
        sa.Column("suggested_next_action", sa.Text(), nullable=True),
        sa.Column("user_correction_json", sa.JSON(), nullable=True),
        sa.Column("warnings_json", sa.JSON(), nullable=True),
        sa.Column("local_classifier_json", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_observations_id"), "observations", ["id"], unique=False)
    op.create_index(op.f("ix_observations_user_id"), "observations", ["user_id"], unique=False)
    op.create_index(
        op.f("ix_observations_created_at"), "observations", ["created_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_observations_created_at"), table_name="observations")
    op.drop_index(op.f("ix_observations_user_id"), table_name="observations")
    op.drop_index(op.f("ix_observations_id"), table_name="observations")
    op.drop_table("observations")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_index(op.f("ix_users_id"), table_name="users")
    op.drop_table("users")
