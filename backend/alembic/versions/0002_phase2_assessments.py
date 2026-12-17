"""phase2 assessments schema

Revision ID: 0002_phase2_assessments
Revises: 0001_phase1_init
Create Date: 2026-12-17
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0002_phase2_assessments"
down_revision: str | Sequence[str] | None = "0001_phase1_init"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_JSON = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "scale_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("scale_code", sa.String(length=32), nullable=False),
        sa.Column("scale_name", sa.String(length=64), nullable=False),
        sa.Column("answers", _JSON, nullable=False),
        sa.Column("total_score", sa.Integer(), nullable=False),
        sa.Column("severity_level", sa.String(length=32), nullable=False),
        sa.Column("interpretation", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scale_records_user_id", "scale_records", ["user_id"], unique=False)
    op.create_index("ix_scale_records_scale_code", "scale_records", ["scale_code"], unique=False)
    op.create_index("ix_scale_records_created_at", "scale_records", ["created_at"], unique=False)

    op.create_table(
        "assessments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("scale_record_id", sa.Integer(), nullable=True),
        sa.Column("modalities_used", _JSON, nullable=False),
        sa.Column("scale_summary", _JSON, nullable=True),
        sa.Column("expression_result", _JSON, nullable=True),
        sa.Column("htp_result", _JSON, nullable=True),
        sa.Column("voice_result", _JSON, nullable=True),
        sa.Column("wearable_snapshot", _JSON, nullable=True),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column("risk_level", sa.String(length=20), nullable=False),
        sa.Column("headline", sa.String(length=128), nullable=False),
        sa.Column("fusion_summary", sa.Text(), nullable=False),
        sa.Column("radar_dimensions", _JSON, nullable=False),
        sa.Column("recommendations", _JSON, nullable=False),
        sa.Column("model_used", sa.String(length=64), nullable=False),
        sa.Column("used_ai_mock_engine", sa.Boolean(), nullable=False),
        sa.Column("disclaimer_version", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scale_record_id"], ["scale_records.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_assessments_user_id", "assessments", ["user_id"], unique=False)
    op.create_index("ix_assessments_created_at", "assessments", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_assessments_created_at", table_name="assessments")
    op.drop_index("ix_assessments_user_id", table_name="assessments")
    op.drop_table("assessments")
    op.drop_index("ix_scale_records_created_at", table_name="scale_records")
    op.drop_index("ix_scale_records_scale_code", table_name="scale_records")
    op.drop_index("ix_scale_records_user_id", table_name="scale_records")
    op.drop_table("scale_records")
