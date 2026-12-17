from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.response import ApiResponse, ok
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
    RagQueryOut,
    RagQueryRequest,
)
from app.services.rag_service import (
    create_knowledge_document,
    list_knowledge_documents,
    query_knowledge_rag,
)

router = APIRouter(prefix="/knowledge", tags=["心理科普知识库与RAG问答"])


@router.get("/documents", response_model=ApiResponse[list[KnowledgeDocumentOut]])
async def get_documents(
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[KnowledgeDocumentOut]]:
    """获取已收录并向量化的心理知识库文档列表。"""
    return ok(await list_knowledge_documents(db))


@router.post("/documents", response_model=ApiResponse[KnowledgeDocumentOut])
async def upload_document(
    payload: KnowledgeDocumentCreate,
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[KnowledgeDocumentOut]:
    """新增知识库文档并自动执行切片与向量化入库。"""
    return ok(await create_knowledge_document(db, payload), message="知识文档已入库并向量化")


@router.post("/query", response_model=ApiResponse[RagQueryOut])
async def rag_ask(
    payload: RagQueryRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[RagQueryOut]:
    """基于 pgvector 语义检索与 LLM 生成心理健康科普解答。"""
    return ok(await query_knowledge_rag(db, payload.question, payload.top_k))
