from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

# 在 PostgreSQL 下使用 JSONB 以支持索引与高效查询，本地兼容模式下回退标准 JSON
_JSONType = JSON().with_variant(JSONB(), "postgresql")


def _utc_now() -> datetime:
    """返回当前 UTC 时间。"""
    return datetime.now(UTC)


class ScaleRecord(Base):
    """标准化心理量表测评记录表（PHQ-9 / GAD-7 等客观计分结果）。"""

    __tablename__ = "scale_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scale_code: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    scale_name: Mapped[str] = mapped_column(String(64), nullable=False)
    answers: Mapped[list[int]] = mapped_column(_JSONType, nullable=False)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False)
    severity_level: Mapped[str] = mapped_column(String(32), nullable=False)
    interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )


class Assessment(Base):
    """多模态心理综合评估报告主表（融合量表、表情、HTP绘画、语音与手环体征）。"""

    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scale_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("scale_records.id", ondelete="SET NULL"), nullable=True
    )

    # 各模态结构化分析结果摘要
    modalities_used: Mapped[list[str]] = mapped_column(_JSONType, nullable=False)
    scale_summary: Mapped[dict[str, Any] | None] = mapped_column(_JSONType, nullable=True)
    expression_result: Mapped[dict[str, Any] | None] = mapped_column(_JSONType, nullable=True)
    htp_result: Mapped[dict[str, Any] | None] = mapped_column(_JSONType, nullable=True)
    voice_result: Mapped[dict[str, Any] | None] = mapped_column(_JSONType, nullable=True)
    wearable_snapshot: Mapped[dict[str, Any] | None] = mapped_column(_JSONType, nullable=True)

    # 融合输出指标与雷达图维度
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)  # low | moderate | high
    headline: Mapped[str] = mapped_column(String(128), nullable=False)
    fusion_summary: Mapped[str] = mapped_column(Text, nullable=False)
    radar_dimensions: Mapped[list[dict[str, Any]]] = mapped_column(_JSONType, nullable=False)
    recommendations: Mapped[list[str]] = mapped_column(_JSONType, nullable=False)

    model_used: Mapped[str] = mapped_column(String(64), nullable=False)
    used_ai_mock_engine: Mapped[bool] = mapped_column(default=True, nullable=False)
    disclaimer_version: Mapped[str] = mapped_column(String(32), default="WPA-v1.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, index=True, nullable=False
    )
