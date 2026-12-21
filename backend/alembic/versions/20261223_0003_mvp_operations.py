"""Add explicit application administrators and safe operational records.

Revision ID: 20261223_0003
Revises: 20261222_0002
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "20261223_0003"
down_revision: str | None = "20261222_0002"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None

JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "application_administrators",
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "granted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["users.application_id", "users.id"],
            name="fk_application_administrators_user_app",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("application_id", "user_id"),
    )
    op.create_table(
        "query_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("request_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("question_hash", sa.String(length=64), nullable=True),
        sa.Column("collection_ids", JSON_TYPE, nullable=False),
        sa.Column("retrieved_chunk_ids", JSON_TYPE, nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("model_id", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("latency_ms >= 0", name="ck_query_logs_nonnegative_latency"),
        sa.ForeignKeyConstraint(
            ["application_id", "user_id"],
            ["users.application_id", "users.id"],
            name="fk_query_logs_user_app",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("application_id", "request_id", name="uq_query_logs_app_request"),
    )
    op.create_index(
        "ix_query_logs_application_created",
        "query_logs",
        ["application_id", "created_at"],
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("resource_type", sa.String(length=80), nullable=False),
        sa.Column("resource_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("outcome", sa.String(length=40), nullable=False),
        sa.Column("metadata", JSON_TYPE, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name="fk_audit_events_application",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_audit_events_application_created",
        "audit_events",
        ["application_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_audit_events_application_created", table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_index("ix_query_logs_application_created", table_name="query_logs")
    op.drop_table("query_logs")
    op.drop_table("application_administrators")
