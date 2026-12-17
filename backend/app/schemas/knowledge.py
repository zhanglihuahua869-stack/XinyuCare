from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeDocumentCreate(BaseModel):
    """新增知识库科普文档请求。"""

    title: str = Field(..., min_length=2, max_length=160)
    category: str = Field(..., min_length=1, max_length=48)
    source: str = Field(default="心域智护心理科普库", max_length=120)
    content: str = Field(..., min_length=20, max_length=20000)


class KnowledgeDocumentOut(BaseModel):
    """知识库文档摘要输出。"""

    id: int
    title: str
    category: str
    source: str
    chunk_count: int
    created_at: datetime


class RagQueryRequest(BaseModel):
    """心理知识库 RAG 智能问答请求。"""

    question: str = Field(..., min_length=2, max_length=500)
    top_k: int = Field(default=3, ge=1, le=6)


class RagSourceItem(BaseModel):
    """RAG 检索命中的知识切片出处。"""

    document_id: int
    document_title: str
    category: str
    source: str
    excerpt: str
    similarity: float


class RagQueryOut(BaseModel):
    """RAG 心理科普问答响应。"""

    answer: str
    sources: list[RagSourceItem]
    model_used: str
    used_ai_mock_engine: bool
    disclaimer: str
