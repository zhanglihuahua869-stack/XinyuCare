import logging

from openai import OpenAIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.response import ApiException
from app.models.assessment import ScaleRecord
from app.schemas.assessment import (
    ScaleChatTurnOut,
    ScaleCode,
    ScaleOptionItem,
    ScaleQuestionItem,
    ScaleTemplateOut,
)

logger = logging.getLogger(__name__)

_STANDARD_OPTIONS = [
    ScaleOptionItem(label="完全不会", score=0),
    ScaleOptionItem(label="有几天", score=1),
    ScaleOptionItem(label="超过一半天数", score=2),
    ScaleOptionItem(label="几乎每天", score=3),
]

_PHQ9_QUESTIONS = [
    "做事时提不起劲或没有兴趣",
    "感到心情低落、沮丧或绝望",
    "入睡困难、睡不安稳或睡眠过多",
    "感觉疲倦或没有活力",
    "食欲不振或吃太多",
    "觉得自己很糟，或觉得自己很失败，让自己或家人失望",
    "对事物专注有困难，例如阅读报纸或看电视时",
    "动作或说话速度缓慢到别人已经察觉，或正好相反，烦躁坐立不安",
    "有不如死掉或用某种方式伤害自己的念头",
]

_GAD7_QUESTIONS = [
    "感到紧张、焦虑或急切",
    "不能够停止或控制担忧",
    "对各种各样的事情担忧过多",
    "很难放松下来",
    "由于不安而无法静坐",
    "变得容易烦恼或急躁",
    "感到似乎将有可怕的事情发生而害怕",
]


def get_scale_templates() -> list[ScaleTemplateOut]:
    """返回系统内置标准化心理量表模板（PHQ-9 与 GAD-7）。"""
    return [
        ScaleTemplateOut(
            code="PHQ-9",
            name="PHQ-9 抑郁症筛查量表",
            description="评估过去两周内情绪低落、兴趣减退与躯体化疲惫频率（仅作初筛参考）",
            max_score=27,
            questions=[
                ScaleQuestionItem(index=i, question=q, options=_STANDARD_OPTIONS)
                for i, q in enumerate(_PHQ9_QUESTIONS)
            ],
        ),
        ScaleTemplateOut(
            code="GAD-7",
            name="GAD-7 广泛性焦虑量表",
            description="评估过去两周内过度担忧、紧张不安与难以放松的频率（仅作初筛参考）",
            max_score=21,
            questions=[
                ScaleQuestionItem(index=i, question=q, options=_STANDARD_OPTIONS)
                for i, q in enumerate(_GAD7_QUESTIONS)
            ],
        ),
    ]


def compute_scale_result(scale_code: ScaleCode, answers: list[int]) -> tuple[str, int, str, str]:
    """
    依据临床标准阈值执行确定性量表计分，绝不将计分交由大模型自由发挥。
    :return: (scale_name, total_score, severity_level, interpretation)
    """
    expected_len = 9 if scale_code == "PHQ-9" else 7
    if len(answers) != expected_len or any(a < 0 or a > 3 for a in answers):
        raise ApiException(
            f"{scale_code} 需要 {expected_len} 道题答案，且每题分值必须在 0~3 之间",
            code=4221,
            status_code=422,
        )

    total = sum(answers)
    if scale_code == "PHQ-9":
        name = "PHQ-9 抑郁症筛查量表"
        if total <= 4:
            level, text = "无显著抑郁倾向", "当前情绪状态整体平稳，建议保持规律作息与适度社交。"
        elif total <= 9:
            level, text = (
                "轻度情绪低落倾向",
                "存在轻度疲惫或兴趣下降信号，建议结合正念呼吸与运动调适。",
            )
        elif total <= 14:
            level, text = (
                "中度抑郁风险信号",
                "近期情绪负荷较明显，建议安排规律心理减压并考虑专业心理咨询。",
            )
        else:
            level, text = (
                "中重度抑郁风险信号",
                "多项核心条目频率较高，强烈建议及时前往医院精神心理科或专业咨询机构进一步评估。",
            )
        # PHQ-9 第9题（自伤/消极念头）单独安全提示
        if answers[8] >= 1:
            text += (
                " 注意：检测到消极念头条目非零，如感痛苦难以承受，"
                "请立即拨打心理援助热线 400-161-9995 或联系亲友医生。"
            )
        return name, total, level, text

    name = "GAD-7 广泛性焦虑量表"
    if total <= 4:
        level, text = "无显著焦虑倾向", "目前心理松弛度较好，保持健康工作生活节奏即可。"
    elif total <= 9:
        level, text = "轻度焦虑波动", "偶有紧张或担忧情绪，可通过腹式呼吸与任务拆解缓解压力。"
    elif total <= 14:
        level, text = "中度焦虑风险信号", "担忧频率偏高并可能伴随躯体紧绷，建议寻求专业心理支持。"
    else:
        level, text = (
            "重度焦虑风险信号",
            "持续处于高度紧张警觉状态，建议尽快就医由专业医生进一步评估干预。",
        )
    return name, total, level, text


async def save_scale_record(
    db: AsyncSession,
    user_id: int,
    scale_code: ScaleCode,
    answers: list[int],
) -> tuple[ScaleRecord, int]:
    """计分并持久化标准量表测评记录。"""
    name, total, level, interpretation = compute_scale_result(scale_code, answers)
    max_score = 27 if scale_code == "PHQ-9" else 21
    record = ScaleRecord(
        user_id=user_id,
        scale_code=scale_code,
        scale_name=name,
        answers=answers,
        total_score=total,
        severity_level=level,
        interpretation=interpretation,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record, max_score


def _infer_score_from_text(message: str) -> int:
    """Mock 模式下依据自然语言关键词估算对应量表分值。"""
    text = message.lower()
    if any(k in text for k in ("每天", "几乎", "一直", "总是", "非常", "严重")):
        return 3
    if any(k in text for k in ("一半", "经常", "挺多", "好几天", "常常")):
        return 2
    if any(k in text for k in ("偶尔", "几天", "一点", "有时")):
        return 1
    return 0


async def guide_scale_chat_turn(
    scale_code: ScaleCode,
    current_step: int,
    user_message: str,
) -> ScaleChatTurnOut:
    """共情式 AI 对话引导：理解用户口述感受并映射建议选项分值（0~3）。"""
    questions = _PHQ9_QUESTIONS if scale_code == "PHQ-9" else _GAD7_QUESTIONS
    clamped_step = min(current_step, len(questions) - 1)
    current_q = questions[clamped_step]
    next_step = min(clamped_step + 1, len(questions))

    gateway = AIGateway()
    if gateway.should_use_mock("chat"):
        suggested = _infer_score_from_text(user_message)
        next_prompt = (
            f"接下来我们看看下一项：最近两周，你是否「{questions[next_step]}」？"
            if next_step < len(questions)
            else "感谢你的坦诚分享，本次量表引导已全部完成，请点击下方按钮确认提交并查看结果。"
        )
        return ScaleChatTurnOut(
            reply=f"谢谢你愿意表达出来，我能理解这种感受并不轻松。已为你参考标记为“{suggested} 分”等级。{next_prompt}",
            suggested_score=suggested,
            next_step=next_step,
            used_ai_mock_engine=True,
        )

    sys_prompt = (
        "你是温和共情的心理评估助手。根据用户对当前量表题目的口述回答，"
        "给出简短共情回应（40字以内），并估算最接近的 0~3 分频率等级（0完全不会,1有几天,2超一半,3几乎每天）。"
        '仅输出 JSON：{"reply": "...", "suggested_score": 0到3整数}'
    )
    user_prompt = (
        f"当前量表 {scale_code} 第 {clamped_step + 1} 题：{current_q}\n用户回答：{user_message}"
    )
    try:
        res, _ = await gateway.chat_json(sys_prompt, user_prompt, temperature=0.3)
        score = max(0, min(3, int(res.get("suggested_score", 1))))
        return ScaleChatTurnOut(
            reply=str(res.get("reply", "谢谢你的分享，已记录你的反馈。")),
            suggested_score=score,
            next_step=next_step,
            used_ai_mock_engine=False,
        )
    except (OpenAIError, ValueError, KeyError, TypeError) as exc:
        logger.warning("量表对话引导调用失败，已降级为本地引导: %s", type(exc).__name__)
        suggested = _infer_score_from_text(user_message)
        return ScaleChatTurnOut(
            reply=f"感谢你的分享，已为你参考匹配为“{suggested} 分”选项，可继续下一题。",
            suggested_score=suggested,
            next_step=next_step,
            used_ai_mock_engine=True,
        )
