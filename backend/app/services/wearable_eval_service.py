import json
import logging
from datetime import UTC, datetime

from openai import OpenAIError
from pydantic import ValidationError

from app.ai.gateway import AIGateway
from app.models.user import PatientProfile
from app.models.wearable import WearableRecord
from app.schemas.wearable import EvaluationDimension, ScenarioCode, WearableAiReportOut

logger = logging.getLogger(__name__)

COMPLIANCE_DISCLAIMER = (
    "免责声明：本报告基于模拟/可穿戴生理指标与大模型辅助分析生成，仅作健康趋势参考与自我关怀提示，"
    "不构成任何医学诊断或治疗依据；如出现持续失眠、心悸或严重情绪困扰，请及时寻求专业精神心理科医生帮助。"
)

_SYSTEM_PROMPT = """你是一位遵循世界精神病学协会(WPA)“人在回路、辅助参考”原则的数字心理健康助手。
请根据用户最近几天的手环生理指标趋势和静息基线，输出结构化的 JSON 评估报告。
要求：
1. 只能输出合法 JSON，不要输出多余说明文字；
2. 严禁使用临床确诊字眼（如“确诊抑郁症/焦虑症”），应使用“倾向、压力信号、建议关注”等温和严谨措辞；
3. JSON 字段结构必须严格为：
{
  "overall_score": 0到100整数,
  "risk_level": "low" | "moderate" | "high",
  "headline": "15字以内核心结论",
  "summary": "60到120字综合生理心理关联总结",
  "dimensions": [
    {
      "category": "心率与自主神经" | "睡眠结构" | "压力负荷(HRV)" | "血氧与基础活力",
      "status": "good" | "attention" | "warning",
      "score": 0到100整数,
      "summary": "30到60字维度解读",
      "recommendations": ["具体可执行建议1", "建议2"]
    }
  ]
}"""


def _build_mock_report(
    records: list[WearableRecord],
    profile: PatientProfile | None,
    scenario: ScenarioCode,
) -> WearableAiReportOut:
    """在 AI_MOCK_MODE=true 或上游接口不可用时生成结构一致的确定性降级报告。"""
    count = max(len(records), 1)
    avg_hr = sum(r.heart_rate for r in records) / count
    avg_sleep = sum(r.sleep_hours for r in records) / count
    avg_deep = sum(r.deep_sleep_hours for r in records) / count
    avg_stress = sum(r.stress_level for r in records) / count
    avg_spo2 = sum(r.blood_oxygen for r in records) / count
    avg_steps = sum(r.steps for r in records) / count
    baseline_hr = profile.baseline_resting_hr if profile else 68

    hr_diff = avg_hr - baseline_hr
    if hr_diff >= 15:
        hr_dim = EvaluationDimension(
            category="心率与自主神经",
            status="warning",
            score=62,
            summary=(
                f"近期均心率 {avg_hr:.0f} bpm，较个人基线（{baseline_hr} bpm）"
                f"偏高 {hr_diff:.0f} bpm，交感神经持续偏活跃。"
            ),
            recommendations=[
                "每日安排 2 次 5 分钟 4-7-8 腹式呼吸",
                "午后减少咖啡及浓茶等刺激性饮品摄入",
            ],
        )
    elif hr_diff >= 8:
        hr_dim = EvaluationDimension(
            category="心率与自主神经",
            status="attention",
            score=76,
            summary=f"近期均心率 {avg_hr:.0f} bpm，略高于个人基线，提示日间精神负荷有所上升。",
            recommendations=["工作每 90 分钟起身拉伸放松 5 分钟", "晚间避免高强度加班用脑"],
        )
    else:
        hr_dim = EvaluationDimension(
            category="心率与自主神经",
            status="good",
            score=90,
            summary=f"近期均心率 {avg_hr:.0f} bpm，贴合个人基线范围，自主神经节律平稳。",
            recommendations=["保持当前规律作息与有氧运动习惯"],
        )

    if avg_sleep < 5.5:
        sleep_dim = EvaluationDimension(
            category="睡眠结构",
            status="warning",
            score=52,
            summary=(
                f"日均睡眠 {avg_sleep:.1f} 小时（深睡仅 {avg_deep:.1f} 小时），"
                "睡眠剥夺会显著放大次日情绪脆弱性。"
            ),
            recommendations=[
                "设定固定熄灯与起床闹钟，减少睡前 1 小时蓝光暴露",
                "睡前可尝试 10 分钟正念身体扫描",
            ],
        )
    elif avg_sleep < 6.8:
        sleep_dim = EvaluationDimension(
            category="睡眠结构",
            status="attention",
            score=71,
            summary=f"日均睡眠 {avg_sleep:.1f} 小时，略低于建议区间，深度恢复时间有待提升。",
            recommendations=["尝试比平时提前 30 分钟上床准备休息", "保持卧室安静与适宜温度"],
        )
    else:
        sleep_dim = EvaluationDimension(
            category="睡眠结构",
            status="good",
            score=92,
            summary=(
                f"日均睡眠 {avg_sleep:.1f} 小时（深睡约 {avg_deep:.1f} 小时），整体睡眠结构良好。"
            ),
            recommendations=["继续保持稳定入睡节律"],
        )

    if avg_stress >= 65:
        stress_dim = EvaluationDimension(
            category="压力负荷(HRV)",
            status="warning",
            score=54,
            summary=f"平均压力指数 {avg_stress:.0f}/100，处于持续高压区间，情绪调节资源消耗较快。",
            recommendations=[
                "拆解近期高压任务并留出每日无打扰缓冲时段",
                "建议结合量表评估进一步了解焦虑/疲惫水平",
            ],
        )
    elif avg_stress >= 45:
        stress_dim = EvaluationDimension(
            category="压力负荷(HRV)",
            status="attention",
            score=74,
            summary=f"平均压力指数 {avg_stress:.0f}/100，处于中等负荷，存在阶段性紧张波动。",
            recommendations=["每日午间或傍晚安排 15 分钟户外散步", "通过情绪日记记录主要压力来源"],
        )
    else:
        stress_dim = EvaluationDimension(
            category="压力负荷(HRV)",
            status="good",
            score=89,
            summary=f"平均压力指数 {avg_stress:.0f}/100，心率变异性指示身心恢复弹性良好。",
            recommendations=["保持张弛有度的生活节奏"],
        )

    vital_status = "good" if avg_steps >= 5000 and avg_spo2 >= 96 else "attention"
    vital_score = 88 if vital_status == "good" else 72
    vital_dim = EvaluationDimension(
        category="血氧与基础活力",
        status=vital_status,
        score=vital_score,
        summary=f"平均血氧 {avg_spo2:.0f}%，日均步数 {avg_steps:.0f} 步。"
        + (
            "日间躯体活动度偏低，适当运动有助于改善情绪多巴胺分泌。"
            if avg_steps < 5000
            else "基础供氧与活动活力维持良好。"
        ),
        recommendations=["每日保证 20~30 分钟日光下快走或轻度拉伸"]
        if avg_steps < 5000
        else ["维持每周 3 次以上中等强度运动"],
    )

    dims = [hr_dim, sleep_dim, stress_dim, vital_dim]
    overall = round(sum(d.score for d in dims) / len(dims))
    if overall < 65:
        risk_level = "high"
        headline = "生理压力信号显著，建议重点干预与休整"
    elif overall < 82:
        risk_level = "moderate"
        headline = "存在轻中度疲劳与压力波动，建议适度减负"
    else:
        risk_level = "low"
        headline = "近期生理指标与恢复节律整体稳健"

    summary = (
        f"近 {len(records)} 天模拟体征显示：均心率 {avg_hr:.0f} bpm、"
        f"平均压力 {avg_stress:.0f}、日均睡眠 {avg_sleep:.1f} 小时。"
        + (
            "交感兴奋与睡眠不足形成叠加信号，建议结合心理量表进一步自检并规律调整作息。"
            if risk_level != "low"
            else "各项指标与个人基线较为匹配，未见明显持续性应激失衡信号。"
        )
    )

    return WearableAiReportOut(
        generated_at=datetime.now(UTC),
        scenario=scenario,
        is_mock_data=True,
        used_ai_mock_engine=True,
        model_used="mock-physiological-evaluator",
        overall_score=overall,
        risk_level=risk_level,
        headline=headline,
        summary=summary,
        dimensions=dims,
        disclaimer=COMPLIANCE_DISCLAIMER,
    )


async def evaluate_wearable_records(
    records: list[WearableRecord],
    profile: PatientProfile | None,
    scenario: ScenarioCode,
) -> WearableAiReportOut:
    """
    结合用户手环数据与个人基线生成 AI 健康评估报告。
    若开启 AI_MOCK_MODE 或上游模型异常，无缝回退至确定性仿真报告。
    """
    gateway = AIGateway()
    if gateway.should_use_mock("chat"):
        return _build_mock_report(records, profile, scenario)

    count = max(len(records), 1)
    payload = {
        "days": len(records),
        "baseline_resting_hr": profile.baseline_resting_hr if profile else 68,
        "baseline_sleep_hours": profile.baseline_sleep_hours if profile else 7.2,
        "avg_heart_rate": round(sum(r.heart_rate for r in records) / count, 1),
        "avg_blood_oxygen": round(sum(r.blood_oxygen for r in records) / count, 1),
        "avg_temperature": round(sum(r.temperature for r in records) / count, 2),
        "avg_stress_level": round(sum(r.stress_level for r in records) / count, 1),
        "avg_steps": round(sum(r.steps for r in records) / count),
        "avg_sleep_hours": round(sum(r.sleep_hours for r in records) / count, 1),
        "avg_deep_sleep_hours": round(sum(r.deep_sleep_hours for r in records) / count, 1),
        "daily_series": [
            {
                "date": r.record_date.isoformat(),
                "hr": r.heart_rate,
                "stress": r.stress_level,
                "sleep": r.sleep_hours,
            }
            for r in records[-7:]
        ],
    }

    try:
        payload_json = json.dumps(payload, ensure_ascii=False)
        raw_json, model_name = await gateway.chat_json(
            system_prompt=_SYSTEM_PROMPT,
            user_prompt=f"以下是用户最近生理监测摘要（JSON）：\n{payload_json}",
        )
        dims = [EvaluationDimension.model_validate(item) for item in raw_json["dimensions"]]
        return WearableAiReportOut(
            generated_at=datetime.now(UTC),
            scenario=scenario,
            is_mock_data=all(r.is_mock for r in records) if records else True,
            used_ai_mock_engine=False,
            model_used=model_name,
            overall_score=int(raw_json["overall_score"]),
            risk_level=raw_json["risk_level"],
            headline=str(raw_json["headline"]),
            summary=str(raw_json["summary"]),
            dimensions=dims,
            disclaimer=COMPLIANCE_DISCLAIMER,
        )
    except (
        OpenAIError,
        ValueError,
        KeyError,
        TypeError,
        ValidationError,
        json.JSONDecodeError,
    ) as exc:
        logger.warning("真实 AI 评估调用异常，已自动降级为仿真评估引擎: %s", type(exc).__name__)
        return _build_mock_report(records, profile, scenario)
