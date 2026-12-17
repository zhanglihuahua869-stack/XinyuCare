"""phase1 initial schema

Revision ID: 0001_phase1_init
Revises:
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_phase1_init"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 若为 PostgreSQL 则自动启用 pgvector 扩展，为阶段三 RAG 检索做准备
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("display_name", sa.String(length=64), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "patient_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("age", sa.Integer(), nullable=True),
        sa.Column("gender", sa.String(length=16), nullable=True),
        sa.Column("baseline_resting_hr", sa.Integer(), nullable=False),
        sa.Column("baseline_sleep_hours", sa.Float(), nullable=False),
        sa.Column("active_mock_scenario", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
    )

    op.create_table(
        "wearable_devices",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("device_name", sa.String(length=100), nullable=False),
        sa.Column("manufacturer", sa.String(length=64), nullable=False),
        sa.Column("model_num", sa.String(length=64), nullable=False),
        sa.Column("device_unique_id", sa.String(length=128), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("is_mock", sa.Boolean(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_wearable_devices_user_id", "wearable_devices", ["user_id"], unique=False)

    op.create_table(
        "wearable_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("scenario_code", sa.String(length=32), nullable=True),
        sa.Column("is_mock", sa.Boolean(), nullable=False),
        sa.Column("heart_rate", sa.Integer(), nullable=False),
        sa.Column("blood_oxygen", sa.Integer(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("stress_level", sa.Integer(), nullable=False),
        sa.Column("steps", sa.Integer(), nullable=False),
        sa.Column("calories", sa.Integer(), nullable=False),
        sa.Column("sleep_hours", sa.Float(), nullable=False),
        sa.Column("deep_sleep_hours", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["wearable_devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "record_date", "is_mock", name="uq_wearable_user_date_mock"),
    )
    op.create_index("ix_wearable_records_is_mock", "wearable_records", ["is_mock"], unique=False)
    op.create_index(
        "ix_wearable_records_record_date", "wearable_records", ["record_date"], unique=False
    )
    op.create_index("ix_wearable_records_user_id", "wearable_records", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_wearable_records_user_id", table_name="wearable_records")
    op.drop_index("ix_wearable_records_record_date", table_name="wearable_records")
    op.drop_index("ix_wearable_records_is_mock", table_name="wearable_records")
    op.drop_table("wearable_records")
    op.drop_index("ix_wearable_devices_user_id", table_name="wearable_devices")
    op.drop_table("wearable_devices")
    op.drop_table("patient_profiles")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
