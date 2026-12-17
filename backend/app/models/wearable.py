from datetime import UTC, date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _utc_now() -> datetime:
    """返回当前 UTC 时间。"""
    return datetime.now(UTC)


class WearableDevice(Base):
    """
    可穿戴设备关联表。
    预留 source_type 与 device_unique_id 字段，便于后续无缝接入华为/小米云 API 及苹果 HealthKit。
    """

    __tablename__ = "wearable_devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    source_type: Mapped[str] = mapped_column(
        String(32), default="mock", nullable=False
    )  # mock | huawei | xiaomi | apple | ble_hr
    device_name: Mapped[str] = mapped_column(String(100), nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(64), default="Virtual", nullable=False)
    model_num: Mapped[str] = mapped_column(String(64), default="SimBand-Pro", nullable=False)
    device_unique_id: Mapped[str] = mapped_column(String(128), nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )


class WearableRecord(Base):
    """每日可穿戴生理指标记录表（严格区分真实数据与模拟演示数据）。"""

    __tablename__ = "wearable_records"
    __table_args__ = (
        UniqueConstraint("user_id", "record_date", "is_mock", name="uq_wearable_user_date_mock"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    device_id: Mapped[int | None] = mapped_column(
        ForeignKey("wearable_devices.id", ondelete="SET NULL"), nullable=True
    )
    record_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="mock", nullable=False)
    scenario_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)

    # 六类核心生理指标
    heart_rate: Mapped[int] = mapped_column(Integer, nullable=False)
    blood_oxygen: Mapped[int] = mapped_column(Integer, nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    stress_level: Mapped[int] = mapped_column(Integer, nullable=False)
    steps: Mapped[int] = mapped_column(Integer, nullable=False)
    calories: Mapped[int] = mapped_column(Integer, nullable=False)
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    deep_sleep_hours: Mapped[float] = mapped_column(Float, default=1.5, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
