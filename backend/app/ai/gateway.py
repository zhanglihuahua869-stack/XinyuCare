import base64
import json
import logging
import re
from typing import Any, Literal

from openai import AsyncOpenAI, OpenAIError

from app.core.config import AISlotConfig, get_settings

logger = logging.getLogger(__name__)

AISlotName = Literal["chat", "vision", "asr", "embedding"]


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """
    从大模型返回文本中容错提取 JSON 对象（兼容 ```json 代码块包裹）。
    :param raw_text: 模型原始输出文本
    :return: 解析后的字典对象
    """
    cleaned = raw_text.strip()
    fenced_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fenced_match:
        cleaned = fenced_match.group(1).strip()
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("模型输出 JSON 顶层必须是对象")
    return parsed


class AIGateway:
    """
    OpenAI 协议通用 AI 调度网关。
    支持分别配置 chat / vision / asr / embedding 四个槽位，兼容官方及任意中转站，
    并在未配置密钥或 AI_MOCK_MODE=true 时提供可控降级能力。
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def get_slot(self, slot_name: AISlotName) -> AISlotConfig:
        """获取指定名称的 AI 槽位配置。"""
        return self.settings.get_ai_slots()[slot_name]

    def should_use_mock(self, slot_name: AISlotName) -> bool:
        """判断是否应走模拟降级模式（全局开关开启或未配置有效 API Key）。"""
        if self.settings.AI_MOCK_MODE:
            return True
        return not self.get_slot(slot_name).is_configured

    def _build_client(self, slot: AISlotConfig) -> AsyncOpenAI:
        """基于槽位配置构造 AsyncOpenAI 客户端。"""
        return AsyncOpenAI(
            api_key=slot.api_key,
            base_url=slot.base_url,
            timeout=float(self.settings.AI_REQUEST_TIMEOUT_SECONDS),
            max_retries=1,
        )

    async def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> tuple[dict[str, Any], str]:
        """调用 chat 槽位并返回结构化 JSON 字典及实际使用的模型名称。"""
        slot = self.get_slot("chat")
        client = self._build_client(slot)
        try:
            response = await client.chat.completions.create(
                model=slot.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            content = response.choices[0].message.content or ""
            return extract_json_object(content), slot.model
        except (OpenAIError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("AI chat 槽位调用失败（model=%s）: %s", slot.model, type(exc).__name__)
            raise

    async def vision_json(
        self,
        system_prompt: str,
        user_prompt: str,
        image_bytes: bytes,
        mime_type: str,
        temperature: float = 0.2,
    ) -> tuple[dict[str, Any], str]:
        """调用 vision 槽位解析图片（表情拍照或 HTP 绘画）并返回结构化 JSON。"""
        slot = self.get_slot("vision")
        client = self._build_client(slot)
        b64_str = base64.b64encode(image_bytes).decode("ascii")
        data_url = f"data:{mime_type};base64,{b64_str}"
        try:
            response = await client.chat.completions.create(
                model=slot.model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    },
                ],
            )
            content = response.choices[0].message.content or ""
            return extract_json_object(content), slot.model
        except (OpenAIError, ValueError, json.JSONDecodeError) as exc:
            logger.warning("AI vision 槽位调用失败（model=%s）: %s", slot.model, type(exc).__name__)
            raise

    async def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str,
    ) -> tuple[str, str]:
        """调用 asr 槽位执行语音转写，返回转写文本与所用模型名。"""
        slot = self.get_slot("asr")
        client = self._build_client(slot)
        try:
            result = await client.audio.transcriptions.create(
                model=slot.model,
                file=(filename, audio_bytes),
            )
            return result.text.strip(), slot.model
        except OpenAIError as exc:
            logger.warning("AI asr 槽位调用失败（model=%s）: %s", slot.model, type(exc).__name__)
            raise

    async def embed_texts(self, texts: list[str]) -> tuple[list[list[float]], str]:
        """调用 embedding 槽位生成文本向量列表，返回向量组及所用模型名。"""
        slot = self.get_slot("embedding")
        client = self._build_client(slot)
        try:
            resp = await client.embeddings.create(model=slot.model, input=texts)
            vectors = [item.embedding for item in resp.data]
            return vectors, slot.model
        except OpenAIError as exc:
            logger.warning(
                "AI embedding 槽位调用失败（model=%s）: %s", slot.model, type(exc).__name__
            )
            raise
