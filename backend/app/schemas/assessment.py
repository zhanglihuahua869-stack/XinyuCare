from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ScaleCode = Literal["PHQ-9", "GAD-7"]
RiskLevel = Literal["low", "moderate", "high"]


class ScaleOptionItem(BaseModel):
    """量表选项定义。"""

    label: str
    score: int


class ScaleQuestionItem(BaseModel):
    """单个标准化量表题目。"""

    index: int
    question: str
    options: list[ScaleOptionItem]


class ScaleTemplateOut(BaseModel):
    """标准化量表模板输出。"""

    code: ScaleCode
    name: str
    description: str
    max_score: int
    questions: list[ScaleQuestionItem]


class ScaleSubmitRequest(BaseModel):
    """提交标准化量表答卷入参。"""

    scale_code: ScaleCode
    answers: list[int] = Field(..., min_length=7, max_length=9)


class ScaleRecordOut(BaseModel):
    """量表评测结果响应。"""

    id: int
    scale_code: ScaleCode
    scale_name: str
    total_score: int
    max_score: int
    severity_level: str
    interpretation: str
    created_at: datetime


class ScaleChatTurnRequest(BaseModel):
    """AI 量表对话式引导请求。"""

    scale_code: ScaleCode = "PHQ-9"
    current_step: int = Field(default=0, ge=0, le=9)
    user_message: str = Field(..., min_length=1, max_length=500)


class ScaleChatTurnOut(BaseModel):
    """AI 对话式引导响应（含共情回复与建议选项分值）。"""

    reply: str
    suggested_score: int | None = Field(default=None, ge=0, le=3)
    next_step: int
    used_ai_mock_engine: bool


class ModalityAnalysisOut(BaseModel):
    """单个非文本模态（表情 / HTP绘画 / 语音）分析结论。"""

    modality: Literal["expression", "htp", "voice"]
    emotion_label: str
    valence_score: int = Field(..., ge=0, le=100)
    stress_clues: list[str]
    summary: str
    transcript: str | None = None
    model_used: str
    used_ai_mock_engine: bool


class RadarDimension(BaseModel):
    """融合报告雷达图维度。"""

    dimension: str
    score: int = Field(..., ge=0, le=100)


class FusionAssessmentRequest(BaseModel):
    """发起多模态综合融合评估请求（至少提供 1 项模态结果）。"""

    scale_record_id: int | None = None
    expression_result: dict[str, Any] | None = None
    htp_result: dict[str, Any] | None = None
    voice_result: dict[str, Any] | None = None
    include_wearable: bool = True


class AssessmentOut(BaseModel):
    """多模态融合心理评估综合报告输出。"""

    id: int
    modalities_used: list[str]
    scale_summary: dict[str, Any] | None = None
    expression_result: dict[str, Any] | None = None
    htp_result: dict[str, Any] | None = None
    voice_result: dict[str, Any] | None = None
    wearable_snapshot: dict[str, Any] | None = None
    overall_score: int = Field(..., ge=0, le=100)
    risk_level: RiskLevel
    headline: str
    fusion_summary: str
    radar_dimensions: list[RadarDimension]
    recommendations: list[str]
    model_used: str
    used_ai_mock_engine: bool
    disclaimer: str
    created_at: datetime


class AssessmentPageOut(BaseModel):
    """评估历史分页响应。"""

    total: int
    page: int
    page_size: int
    items: list[AssessmentOut]
