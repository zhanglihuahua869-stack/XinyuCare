import json
import logging
from typing import Any

from openai import OpenAIError
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.response import ApiException
from app.models.assessment import Assessment, ScaleRecord
from app.models.wearable import WearableRecord
from app.schemas.assessment import (
    AssessmentOut,
    FusionAssessmentRequest,
    RadarDimension,
    RiskLevel,
)
from app.services.wearable_eval_service import COMPLIANCE_DISCLAIMER

logger = logging.getLogger(__name__)

_FUSION_SYSTEM_PROMPT = """你是遵循 WPA“人在回路、可以告知但不能决定”原则的 AI 心理多模态融合评估助手。
请综合用户的标准量表得分、面部表情、HTP 房树人绘画、语音情绪以及近期手环生理体征，输出 JSON 融合评估报告。
要求：严禁出现确诊字眼，所有风险描述采用温和客观建议；仅输出 JSON：
{
  "overall_score": 0到100整数(越高表示身心状态越好),
  "risk_level": "low" | "moderate" | "high",
  "headline": "20字以内综合标题",
  "fusion_summary": "80到150字跨模态交叉印证分析总结",
  "recommendations": ["具体建议1", "建议2", "建议3"]
}"""


def _scale_to_wellness_score(scale: ScaleRecord) -> int:
    """将标准量表逆向换算为 0~100 身心健康指数（分数越高状态越好）。"""
    max_s = 27 if scale.scale_code == "PHQ-9" else 21
    ratio = min(1.0, max(0.0, scale.total_score / max_s))
    return round((1.0 - ratio) * 100)


async def _load_wearable_snapshot(db: AsyncSession, user_id: int) -> dict[str, Any] | None:
    """提取用户最近 7 天手环体征均值快照。"""
    stmt = (
        select(WearableRecord)
        .where(WearableRecord.user_id == user_id)
        .order_by(WearableRecord.record_date.desc())
        .limit(7)
    )
    rows = list((await db.execute(stmt)).scalars().all())
    if not rows:
        return None
    n = len(rows)
    return {
        "days": n,
        "is_mock": all(r.is_mock for r in rows),
        "avg_heart_rate": round(sum(r.heart_rate for r in rows) / n, 1),
        "avg_stress_level": round(sum(r.stress_level for r in rows) / n, 1),
        "avg_sleep_hours": round(sum(r.sleep_hours for r in rows) / n, 1),
        "avg_blood_oxygen": round(sum(r.blood_oxygen for r in rows) / n, 1),
    }


def _build_radar_dimensions(
    scale_summary: dict[str, Any] | None,
    expression: dict[str, Any] | None,
    htp: dict[str, Any] | None,
    voice: dict[str, Any] | None,
    wearable: dict[str, Any] | None,
) -> list[RadarDimension]:
    """根据各已完成模态构建 5 维评估雷达图指标。"""
    scale_val = int(scale_summary["wellness_score"]) if scale_summary else 75
    expr_val = int(expression.get("valence_score", 72)) if expression else 72
    htp_val = int(htp.get("valence_score", 74)) if htp else 74
    voice_val = int(voice.get("valence_score", 70)) if voice else 70

    if wearable:
        sleep_part = min(100, round(float(wearable["avg_sleep_hours"]) / 8.0 * 100))
        stress_part = max(0, 100 - round(float(wearable["avg_stress_level"])))
        wearable_val = round((sleep_part + stress_part) / 2)
    else:
        wearable_val = 75

    return [
        RadarDimension(dimension="量表自评稳定度", score=scale_val),
        RadarDimension(dimension="面部情绪效价", score=expr_val),
        RadarDimension(dimension="绘画投射安全感", score=htp_val),
        RadarDimension(dimension="语音语意松弛度", score=voice_val),
        RadarDimension(dimension="手环生理恢复力", score=wearable_val),
    ]


def _to_assessment_out(item: Assessment) -> AssessmentOut:
    """将数据库 Assessment 实体转换为统一响应对象。"""
    return AssessmentOut(
        id=item.id,
        modalities_used=item.modalities_used,
        scale_summary=item.scale_summary,
        expression_result=item.expression_result,
        htp_result=item.htp_result,
        voice_result=item.voice_result,
        wearable_snapshot=item.wearable_snapshot,
        overall_score=item.overall_score,
        risk_level=item.risk_level,  # type: ignore[arg-type]
        headline=item.headline,
        fusion_summary=item.fusion_summary,
        radar_dimensions=[RadarDimension.model_validate(d) for d in item.radar_dimensions],
        recommendations=item.recommendations,
        model_used=item.model_used,
        used_ai_mock_engine=item.used_ai_mock_engine,
        disclaimer=COMPLIANCE_DISCLAIMER,
        created_at=item.created_at,
    )


async def create_fusion_assessment(
    db: AsyncSession,
    user_id: int,
    payload: FusionAssessmentRequest,
) -> AssessmentOut:
    """整合多模态评估结果与近期手环生理体征，生成并持久化融合心理评估报告。"""
    modalities: list[str] = []
    scale_summary: dict[str, Any] | None = None
    scale_record_id: int | None = None

    if payload.scale_record_id is not None:
        res = await db.execute(
            select(ScaleRecord).where(
                ScaleRecord.id == payload.scale_record_id,
                ScaleRecord.user_id == user_id,
            )
        )
        scale_rec = res.scalar_one_or_none()
        if scale_rec is None:
            raise ApiException("关联的量表记录不存在或无权访问", code=4041, status_code=404)
        scale_record_id = scale_rec.id
        modalities.append("scale")
        scale_summary = {
            "scale_code": scale_rec.scale_code,
            "total_score": scale_rec.total_score,
            "severity_level": scale_rec.severity_level,
            "wellness_score": _scale_to_wellness_score(scale_rec),
        }

    if payload.expression_result:
        modalities.append("expression")
    if payload.htp_result:
        modalities.append("htp")
    if payload.voice_result:
        modalities.append("voice")

    if not modalities:
        raise ApiException(
            "至少需要完成 1 项心理检测模态后再发起融合评估", code=4007, status_code=400
        )

    wearable_snapshot = (
        await _load_wearable_snapshot(db, user_id) if payload.include_wearable else None
    )
    if wearable_snapshot is not None:
        modalities.append("wearable")

    radar = _build_radar_dimensions(
        scale_summary,
        payload.expression_result,
        payload.htp_result,
        payload.voice_result,
        wearable_snapshot,
    )
    avg_score = round(sum(d.score for d in radar) / len(radar))
    default_risk: RiskLevel = (
        "high" if avg_score < 60 else ("moderate" if avg_score < 78 else "low")
    )

    overall_score = avg_score
    risk_level: RiskLevel = default_risk
    headline = (
        "存在显著情绪与生理应激信号"
        if risk_level == "high"
        else (
            "轻中度心理负荷，建议规律调节" if risk_level == "moderate" else "多模态评估整体平稳良好"
        )
    )
    fusion_summary = (
        f"本次融合评估共采集 {', '.join(modalities)} 共 {len(modalities)} 路信息，"
        f"综合平衡分 {overall_score}/100。"
        + (
            "主客观信号提示近期精力与情绪恢复压力较高，建议及时安排规律休整并关注专业咨询资源。"
            if risk_level != "low"
            else "主客观模态印证良好，情绪调节弹性与生理恢复基础稳定。"
        )
    )
    recommendations = [
        "保持每日 7 小时以上规律睡眠与固定起床时间",
        "每周安排至少 3 次 30 分钟中等强度有氧运动",
        "持续通过情绪日记与手环趋势观察自我恢复进展",
    ]
    model_used = "mock-multimodal-fusion"
    used_mock = True

    gateway = AIGateway()
    if not gateway.should_use_mock("chat"):
        fusion_input = {
            "modalities": modalities,
            "scale": scale_summary,
            "expression": payload.expression_result,
            "htp": payload.htp_result,
            "voice": payload.voice_result,
            "wearable": wearable_snapshot,
        }
        try:
            ai_res, model_used = await gateway.chat_json(
                system_prompt=_FUSION_SYSTEM_PROMPT,
                user_prompt=f"请融合以下多模态心理与体征信息：\n{json.dumps(fusion_input, ensure_ascii=False)}",
            )
            overall_score = max(0, min(100, int(ai_res["overall_score"])))
            risk_level = ai_res["risk_level"]
            headline = str(ai_res["headline"])
            fusion_summary = str(ai_res["fusion_summary"])
            recommendations = [str(r) for r in ai_res.get("recommendations", recommendations)]
            used_mock = False
        except (OpenAIError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
            logger.warning("多模态融合调用 AI 失败，已回退本地融合结论: %s", type(exc).__name__)

    assessment = Assessment(
        user_id=user_id,
        scale_record_id=scale_record_id,
        modalities_used=modalities,
        scale_summary=scale_summary,
        expression_result=payload.expression_result,
        htp_result=payload.htp_result,
        voice_result=payload.voice_result,
        wearable_snapshot=wearable_snapshot,
        overall_score=overall_score,
        risk_level=risk_level,
        headline=headline,
        fusion_summary=fusion_summary,
        radar_dimensions=[d.model_dump() for d in radar],
        recommendations=recommendations,
        model_used=model_used,
        used_ai_mock_engine=used_mock,
    )
    db.add(assessment)
    await db.commit()
    await db.refresh(assessment)
    return _to_assessment_out(assessment)


async def list_user_assessments(
    db: AsyncSession,
    user_id: int,
    page: int,
    page_size: int,
) -> tuple[int, list[AssessmentOut]]:
    """分页查询当前用户个人的多模态评估报告历史。"""
    count_stmt = select(func.count()).select_from(Assessment).where(Assessment.user_id == user_id)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = (
        select(Assessment)
        .where(Assessment.user_id == user_id)
        .order_by(desc(Assessment.created_at), desc(Assessment.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list((await db.execute(stmt)).scalars().all())
    return total, [_to_assessment_out(item) for item in items]
