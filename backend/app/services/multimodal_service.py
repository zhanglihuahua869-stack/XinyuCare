import json
import logging

from openai import OpenAIError

from app.ai.gateway import AIGateway
from app.schemas.assessment import ModalityAnalysisOut

logger = logging.getLogger(__name__)

_EXPRESSION_PROMPT = """你是多模态心理辅助评估助手。请分析这张面部表情照片的情绪线索，严禁做临床医学诊断。
仅输出 JSON：
{
  "emotion_label": "平静自然" | "轻度疲惫" | "紧张焦虑线索" | "情绪低落线索" | "愉悦放松",
  "valence_score": 0到100整数(越高越积极平稳),
  "stress_clues": ["观察线索1", "线索2"],
  "summary": "40到80字温和客观描述"
}"""

_HTP_PROMPT = """你是熟悉 HTP（房-树-人）投射绘画分析的心理健康助手。
请从构图大小、位置、线条与元素细节分析画作可能反映的心理状态线索，严禁做病理确诊。
仅输出 JSON：
{
  "emotion_label": "安全稳定" | "内向防御" | "压力宣泄" | "渴望支持",
  "valence_score": 0到100整数(越高越稳定积极),
  "stress_clues": ["绘画特征线索1", "线索2"],
  "summary": "50到90字投射分析建议"
}"""

_VOICE_TEXT_PROMPT = """你是语音情绪分析助手。请根据用户语音转写文本判断情绪倾向，严禁使用临床确诊字眼。
仅输出 JSON：
{
  "emotion_label": "平稳叙事" | "倾诉减压" | "焦虑紧绷" | "低落疲惫",
  "valence_score": 0到100整数(越高越积极平稳),
  "stress_clues": ["语义线索1", "线索2"],
  "summary": "40到80字情绪总结"
}"""


async def analyze_expression_image(
    image_bytes: bytes,
    mime_type: str,
) -> ModalityAnalysisOut:
    """调用 LLM_VISION 槽位分析面部表情照片情绪线索。"""
    gateway = AIGateway()
    if gateway.should_use_mock("vision"):
        return ModalityAnalysisOut(
            modality="expression",
            emotion_label="轻度疲惫与轻微紧绷",
            valence_score=68,
            stress_clues=["眉心微蹙与眼周疲劳感", "面部肌肉舒展度中等"],
            summary="从面部轮廓与神态来看，整体尚保持克制平稳，但眼周透露出一定程度的近期休息不足或轻度工作负荷。",
            model_used="mock-vision-expression",
            used_ai_mock_engine=True,
        )

    try:
        res, model_name = await gateway.vision_json(
            system_prompt=_EXPRESSION_PROMPT,
            user_prompt="请分析这张面部图片的情绪线索并返回标准 JSON。",
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
        return ModalityAnalysisOut(
            modality="expression",
            emotion_label=str(res["emotion_label"]),
            valence_score=max(0, min(100, int(res["valence_score"]))),
            stress_clues=[str(c) for c in res.get("stress_clues", [])],
            summary=str(res["summary"]),
            model_used=model_name,
            used_ai_mock_engine=False,
        )
    except (OpenAIError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        logger.warning("表情识别异常，已自动降级 Mock: %s", type(exc).__name__)
        return ModalityAnalysisOut(
            modality="expression",
            emotion_label="轻度疲惫与轻微紧绷",
            valence_score=68,
            stress_clues=["上游视觉模型暂不可用，已切换本地参考特征"],
            summary="视觉服务降级模式下给出的参考状态：神态整体平稳，建议适当放松眼部与肩颈肌肉。",
            model_used="mock-vision-fallback",
            used_ai_mock_engine=True,
        )


async def analyze_htp_drawing(
    image_bytes: bytes,
    mime_type: str,
) -> ModalityAnalysisOut:
    """调用 LLM_VISION 槽位解析 HTP（房树人）绘画作品心理线索。"""
    gateway = AIGateway()
    if gateway.should_use_mock("vision"):
        return ModalityAnalysisOut(
            modality="htp",
            emotion_label="温和内省与安全需求",
            valence_score=74,
            stress_clues=[
                "房屋与树木构图居中偏稳，基础安全感较好",
                "线条留白适中，存在适度自我保护边界",
            ],
            summary="画作结构整体较为完整均衡，反映出具备基本情绪自我调节意愿，但在当前阶段更偏好安静稳定的独处空间。",
            model_used="mock-vision-htp",
            used_ai_mock_engine=True,
        )

    try:
        res, model_name = await gateway.vision_json(
            system_prompt=_HTP_PROMPT,
            user_prompt="请从房、树、人三元素构图与笔触特征出发分析这幅 HTP 画作，返回标准 JSON。",
            image_bytes=image_bytes,
            mime_type=mime_type,
        )
        return ModalityAnalysisOut(
            modality="htp",
            emotion_label=str(res["emotion_label"]),
            valence_score=max(0, min(100, int(res["valence_score"]))),
            stress_clues=[str(c) for c in res.get("stress_clues", [])],
            summary=str(res["summary"]),
            model_used=model_name,
            used_ai_mock_engine=False,
        )
    except (OpenAIError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        logger.warning("HTP 绘画解析异常，已自动降级 Mock: %s", type(exc).__name__)
        return ModalityAnalysisOut(
            modality="htp",
            emotion_label="温和内省与安全需求",
            valence_score=74,
            stress_clues=["构图比例整体平衡（降级参考）"],
            summary="视觉服务降级模式下给出的投射参考：画作展现基本的心理安定感，建议通过日记进一步表达内心想法。",
            model_used="mock-htp-fallback",
            used_ai_mock_engine=True,
        )


async def analyze_voice_recording(
    audio_bytes: bytes,
    filename: str,
) -> ModalityAnalysisOut:
    """调用 ASR 槽位转写语音并交由 LLM_CHAT 提取情绪倾向。"""
    gateway = AIGateway()
    if gateway.should_use_mock("asr"):
        transcript = "最近工作节奏比较紧凑，晚上偶尔会想太多事情，但整体还是希望调整好状态。"
        return ModalityAnalysisOut(
            modality="voice",
            emotion_label="轻度压力倾诉",
            valence_score=66,
            stress_clues=["提及夜间思虑偏多", "具备主动调节与倾诉意愿"],
            summary="语音语意体现出近期事务压力带来的轻微思虑负担，但积极求助与自我调整意愿明确。",
            transcript=transcript,
            model_used="mock-asr-emotion",
            used_ai_mock_engine=True,
        )

    try:
        transcript, asr_model = await gateway.transcribe_audio(audio_bytes, filename)
        if gateway.should_use_mock("chat") or not transcript:
            return ModalityAnalysisOut(
                modality="voice",
                emotion_label="平稳叙事",
                valence_score=72,
                stress_clues=["已完成语音转写"],
                summary="已成功提取语音文本，整体叙事连贯，建议配合量表进行综合评估。",
                transcript=transcript or "（未识别到清晰人声）",
                model_used=asr_model,
                used_ai_mock_engine=False,
            )

        res, chat_model = await gateway.chat_json(
            system_prompt=_VOICE_TEXT_PROMPT,
            user_prompt=f"语音转写内容：{transcript}",
        )
        return ModalityAnalysisOut(
            modality="voice",
            emotion_label=str(res["emotion_label"]),
            valence_score=max(0, min(100, int(res["valence_score"]))),
            stress_clues=[str(c) for c in res.get("stress_clues", [])],
            summary=str(res["summary"]),
            transcript=transcript,
            model_used=f"{asr_model} + {chat_model}",
            used_ai_mock_engine=False,
        )
    except (OpenAIError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        logger.warning("语音分析异常，已自动降级 Mock: %s", type(exc).__name__)
        return ModalityAnalysisOut(
            modality="voice",
            emotion_label="轻度压力倾诉",
            valence_score=66,
            stress_clues=["语音转写降级参考"],
            summary="语音识别接口暂未接通或超时，当前返回演示情绪摘要。",
            transcript="最近节奏有点快，希望能多睡一会儿。",
            model_used="mock-asr-fallback",
            used_ai_mock_engine=True,
        )
