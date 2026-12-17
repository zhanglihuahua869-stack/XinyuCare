from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# 优先查找项目根目录 .env，其次 backend/.env
_ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"
_BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
_ENV_FILE = str(_ROOT_ENV if _ROOT_ENV.exists() else _BACKEND_ENV)


class AISlotConfig:
    """单个 AI 能力槽位配置视图。"""

    def __init__(self, slot_name: str, base_url: str, api_key: str, model: str) -> None:
        self.slot_name = slot_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    @property
    def is_configured(self) -> bool:
        """判断是否已配置非空 API Key 与模型名。"""
        return bool(self.api_key.strip() and self.model.strip() and self.base_url.strip())


class Settings(BaseSettings):
    """全局应用配置，支持从环境变量及 .env 文件加载。"""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "XinyuCare"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # 安全与 JWT 配置
    JWT_SECRET_KEY: str = Field(default="xinyucare-dev-secret-key-change-in-production-32bytes")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # 数据库连接（默认面向 PostgreSQL；本地无 Docker 时可通过 .env 覆盖为 sqlite+aiosqlite）
    DATABASE_URL: str = "postgresql+asyncpg://xinyucare:xinyucare_dev_pwd@localhost:5432/xinyucare"

    # AI 通用多槽位配置（兼容任意 OpenAI 协议官方/中转站）
    AI_MOCK_MODE: bool = True
    AI_REQUEST_TIMEOUT_SECONDS: int = 30

    LLM_CHAT_BASE_URL: str = "https://api.openai.com/v1"
    LLM_CHAT_API_KEY: str = ""
    LLM_CHAT_MODEL: str = "gpt-4o-mini"

    LLM_VISION_BASE_URL: str = "https://api.openai.com/v1"
    LLM_VISION_API_KEY: str = ""
    LLM_VISION_MODEL: str = "gpt-4o-mini"

    ASR_BASE_URL: str = "https://api.openai.com/v1"
    ASR_API_KEY: str = ""
    ASR_MODEL: str = "whisper-1"

    EMBEDDING_BASE_URL: str = "https://api.openai.com/v1"
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIM: int = 1536

    @property
    def cors_origin_list(self) -> list[str]:
        """解析逗号分隔的允许跨域来源列表。"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def get_ai_slots(self) -> dict[str, AISlotConfig]:
        """返回四个标准 AI 能力槽位配置字典。"""
        return {
            "chat": AISlotConfig(
                "chat", self.LLM_CHAT_BASE_URL, self.LLM_CHAT_API_KEY, self.LLM_CHAT_MODEL
            ),
            "vision": AISlotConfig(
                "vision", self.LLM_VISION_BASE_URL, self.LLM_VISION_API_KEY, self.LLM_VISION_MODEL
            ),
            "asr": AISlotConfig("asr", self.ASR_BASE_URL, self.ASR_API_KEY, self.ASR_MODEL),
            "embedding": AISlotConfig(
                "embedding",
                self.EMBEDDING_BASE_URL,
                self.EMBEDDING_API_KEY,
                self.EMBEDDING_MODEL,
            ),
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取缓存后的全局配置实例。"""
    return Settings()
