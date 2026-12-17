from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

ScenarioCode = Literal["normal", "anxiety", "insomnia"]


class ScenarioOption(BaseModel):
    """演示剧本选项描述。"""

    code: ScenarioCode
    name: str
    description: str
    virtual_device_name: str
    virtual_model: str
    tag_type: Literal["success", "warning", "danger"]


class MockSessionRequest(BaseModel):
    """切换或初始化模拟演示剧本入参。"""

    scenario: ScenarioCode = "normal"
    days: int = Field(default=30, ge=7, le=90)


class WearableRealtimePoint(BaseModel):
    """实时体征采样点。"""

    timestamp: datetime
    scenario: ScenarioCode
    source_type: str
    device_name: str
    is_mock: bool = True
    heart_rate: int
    blood_oxygen: int
    temperature: float
    stress_level: int
    steps: int
    calories: int
    sleep_hours: float
    deep_sleep_hours: float
    warning_flags: list[str] = Field(default_factory=list)


class WearableDailyItem(BaseModel):
    """按日汇总的体征历史记录。"""

    record_date: date
    source_type: str
    scenario_code: str | None = None
    is_mock: bool = True
    heart_rate: int
    blood_oxygen: int
    temperature: float
    stress_level: int
    steps: int
    calories: int
    sleep_hours: float
    deep_sleep_hours: float


class WearableHistoryOut(BaseModel):
    """体征历史趋势响应体。"""

    scenario: ScenarioCode
    is_mock: bool = True
    items: list[WearableDailyItem]


class WearableEvalRequest(BaseModel):
    """发起手环生理 AI 健康评估入参。"""

    days: int = Field(default=7, ge=3, le=30)
    scenario: ScenarioCode | None = None


class EvaluationDimension(BaseModel):
    """单个评估维度结论。"""

    category: str
    status: Literal["good", "attention", "warning"]
    score: int = Field(..., ge=0, le=100)
    summary: str
    recommendations: list[str]


class WearableAiReportOut(BaseModel):
    """AI 手环健康评估结构化报告。"""

    generated_at: datetime
    scenario: ScenarioCode
    is_mock_data: bool = True
    used_ai_mock_engine: bool
    model_used: str
    overall_score: int = Field(..., ge=0, le=100)
    risk_level: Literal["low", "moderate", "high"]
    headline: str
    summary: str
    dimensions: list[EvaluationDimension]
    disclaimer: str
