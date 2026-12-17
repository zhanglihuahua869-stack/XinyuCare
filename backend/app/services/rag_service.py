import hashlib
import logging
import math

from openai import OpenAIError
from pgvector.sqlalchemy import Vector
from sqlalchemy import cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import AIGateway
from app.core.config import get_settings
from app.core.response import ApiException
from app.models.knowledge import KnowledgeChunk, KnowledgeDocument
from app.schemas.knowledge import (
    KnowledgeDocumentCreate,
    KnowledgeDocumentOut,
    RagQueryOut,
    RagSourceItem,
)
from app.services.wearable_eval_service import COMPLIANCE_DISCLAIMER

logger = logging.getLogger(__name__)

_SEED_DOCUMENTS: list[dict[str, str]] = [
    {
        "title": "正念呼吸与自主神经调节指南",
        "category": "呼吸与减压",
        "source": "心域智护心理科普库",
        "content": (
            "当人处于焦虑或急性压力状态时，交感神经兴奋会导致心率上升、呼吸浅快、肌肉紧绷。\n\n"
            "4-7-8 呼吸法是一种简单有效的副交感神经激活技巧：用鼻子平稳吸气 4 秒，屏息保持 7 秒，"
            "再通过嘴唇缓慢匀速呼气 8 秒。延长呼气时间能够刺激迷走神经，帮助心率逐渐回落并提升 HRV（心率变异性）。\n\n"
            "建议每日早晚或感到心悸紧张时连续练习 4 个循环；练习过程中若出现轻微头晕，可恢复自然呼吸节奏。"
        ),
    },
    {
        "title": "睡眠卫生与认知行为干预常识",
        "category": "睡眠管理",
        "source": "心域智护心理科普库",
        "content": (
            "长期入睡困难、夜间易醒或早醒，既可能是心理压力累积的结果，也会反过来降低情绪稳定性。\n\n"
            "认知行为失眠干预（CBT-I）的核心习惯包括：第一，保持固定起床时间，即使前一晚睡得晚也尽量不赖床补觉；"
            "第二，刺激控制原则——如果躺在床上超过 20 分钟仍清醒焦躁，应起身离开卧室做些平静阅读，有困意再回床；"
            "第三，睡前 1 小时远离高亮度手机屏幕，下午两点后减少咖啡因摄入。"
        ),
    },
    {
        "title": "职场高压与情绪耗竭的早期识别",
        "category": "压力管理",
        "source": "心域智护心理科普库",
        "content": (
            "日均高强度工作伴随持续低深睡，容易诱发情绪耗竭（Burnout），典型表现为慢性疲惫、工作抽离感与效能感下降。\n\n"
            "调节方法建议采用任务拆解与微休息策略：每专注 60 至 90 分钟离开工位活动 5 分钟；"
            "下班后建立明确的心理收工仪式（如散步或记录今日完成事项），避免把未竟焦虑带入夜间睡眠。"
            "若持续两周以上出现兴趣明显丧失或难以胜任日常节奏，建议及时寻找心理咨询师或精神心理科医生评估。"
        ),
    },
    {
        "title": "情绪日记与认知重评练习",
        "category": "情绪自助",
        "source": "心域智护心理科普库",
        "content": (
            "情绪标注与书写（Affect Labeling）能够降低杏仁核过度反应，帮助大脑前额叶重新恢复对情绪的梳理能力。\n\n"
            "认知重评三步法：一、客观记录触发事件（发生了什么事实）；二、识别脑中自动出现的灾难化或非黑即白念头；"
            "三、尝试写下一条更均衡、有证据支持的替代视角（例如：这次没做好不代表我毫无价值，只是某一步需要调整）。"
        ),
    },
]


def split_text_chunks(text: str, chunk_size: int = 260, overlap: int = 40) -> list[str]:
    """按段落优先并结合滑动窗口切分文档，避免破坏语义完整性。"""
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(para) > chunk_size:
            if current:
                chunks.append(current)
                current = ""
            start = 0
            while start < len(para):
                end = min(len(para), start + chunk_size)
                chunks.append(para[start:end])
                if end == len(para):
                    break
                start = max(0, end - overlap)
            continue

        candidate = f"{current}\n{para}".strip() if current else para
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            chunks.append(current)
            current = para

    if current:
        chunks.append(current)
    return chunks or [text.strip()]


def build_deterministic_embedding(text: str, dim: int) -> list[float]:
    """
    基于字符 1-gram 与 2-gram 特征哈希生成确定性归一化向量。
    用于在未配置外部 Embedding Key 时使 pgvector 与相似度排序正常跑通。
    """
    vec = [0.0] * dim
    cleaned = "".join(ch for ch in text.lower() if not ch.isspace())
    if not cleaned:
        vec[0] = 1.0
        return vec

    tokens = list(cleaned) + [cleaned[i : i + 2] for i in range(max(0, len(cleaned) - 1))]
    for tok in tokens:
        digest = hashlib.md5(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    """计算两个等长向量的余弦相似度（兼容本地 SQLite 单测检索）。"""
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return max(0.0, min(1.0, dot / (na * nb)))


async def _embed_batch(texts: list[str]) -> tuple[list[list[float]], bool]:
    """生成文本向量，优先使用真实 EMBEDDING 槽位，不可用或维度不匹配时降级确定性哈希向量。"""
    settings = get_settings()
    dim = settings.EMBEDDING_DIM
    gateway = AIGateway()
    if gateway.should_use_mock("embedding"):
        return [build_deterministic_embedding(t, dim) for t in texts], True

    try:
        vectors, _ = await gateway.embed_texts(texts)
        if vectors and len(vectors[0]) == dim:
            return vectors, False
        logger.warning(
            "Embedding 返回维度 (%d) 与配置 EMBEDDING_DIM (%d) 不一致，已降级确定性向量",
            len(vectors[0]) if vectors else 0,
            dim,
        )
    except OpenAIError as exc:
        logger.warning("Embedding 接口异常，已降级确定性向量: %s", type(exc).__name__)
    return [build_deterministic_embedding(t, dim) for t in texts], True


async def ensure_seed_knowledge(db: AsyncSession) -> None:
    """若知识库为空则自动预置权威心理健康基础科普文档。"""
    existing = await db.execute(select(KnowledgeDocument.id).limit(1))
    if existing.scalar_one_or_none() is not None:
        return

    for item in _SEED_DOCUMENTS:
        await create_knowledge_document(
            db,
            KnowledgeDocumentCreate(
                title=item["title"],
                category=item["category"],
                source=item["source"],
                content=item["content"],
            ),
        )


async def create_knowledge_document(
    db: AsyncSession,
    payload: KnowledgeDocumentCreate,
) -> KnowledgeDocumentOut:
    """切片、向量化并写入新心理知识库文档。"""
    dup = await db.execute(
        select(KnowledgeDocument).where(KnowledgeDocument.title == payload.title)
    )
    if dup.scalar_one_or_none() is not None:
        raise ApiException("同名知识库文档已存在", code=4091, status_code=409)

    chunks_text = split_text_chunks(payload.content)
    vectors, _ = await _embed_batch(chunks_text)

    doc = KnowledgeDocument(
        title=payload.title,
        category=payload.category,
        source=payload.source,
        content=payload.content,
        chunk_count=len(chunks_text),
    )
    db.add(doc)
    await db.flush()

    for idx, (txt, vec) in enumerate(zip(chunks_text, vectors, strict=True)):
        db.add(
            KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                chunk_text=txt,
                embedding=vec,
            )
        )
    await db.commit()
    await db.refresh(doc)
    return KnowledgeDocumentOut(
        id=doc.id,
        title=doc.title,
        category=doc.category,
        source=doc.source,
        chunk_count=doc.chunk_count,
        created_at=doc.created_at,
    )


async def list_knowledge_documents(db: AsyncSession) -> list[KnowledgeDocumentOut]:
    """列出全部知识库文档摘要。"""
    await ensure_seed_knowledge(db)
    rows = (
        (await db.execute(select(KnowledgeDocument).order_by(KnowledgeDocument.id.desc())))
        .scalars()
        .all()
    )
    return [
        KnowledgeDocumentOut(
            id=d.id,
            title=d.title,
            category=d.category,
            source=d.source,
            chunk_count=d.chunk_count,
            created_at=d.created_at,
        )
        for d in rows
    ]


async def query_knowledge_rag(
    db: AsyncSession,
    question: str,
    top_k: int = 3,
) -> RagQueryOut:
    """
    执行心理知识库 RAG 检索增强问答：
    - PostgreSQL 下调用 pgvector 原生 cosine_distance 查询
    - SQLite 测试模式下计算向量余弦相似度检索
    """
    await ensure_seed_knowledge(db)
    query_vecs, _ = await _embed_batch([question])
    query_vec = query_vecs[0]

    bind = db.get_bind()
    is_pg = bind is not None and bind.dialect.name == "postgresql"
    sources: list[RagSourceItem] = []

    if is_pg:
        dim = get_settings().EMBEDDING_DIM
        vec_col = cast(KnowledgeChunk.embedding, Vector(dim))
        distance_expr = vec_col.cosine_distance(query_vec).label("distance")
        stmt = (
            select(KnowledgeChunk, KnowledgeDocument, distance_expr)
            .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
            .order_by(distance_expr.asc())
            .limit(top_k)
        )
        rows = (await db.execute(stmt)).all()
        for chunk, doc, dist in rows:
            sim = max(0.0, min(1.0, round(1.0 - float(dist), 4)))
            sources.append(
                RagSourceItem(
                    document_id=doc.id,
                    document_title=doc.title,
                    category=doc.category,
                    source=doc.source,
                    excerpt=chunk.chunk_text,
                    similarity=sim,
                )
            )
    else:
        stmt = select(KnowledgeChunk, KnowledgeDocument).join(
            KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id
        )
        all_rows = (await db.execute(stmt)).all()
        scored = [
            (
                _cosine_similarity(query_vec, list(chunk.embedding)),
                chunk,
                doc,
            )
            for chunk, doc in all_rows
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        for sim, chunk, doc in scored[:top_k]:
            sources.append(
                RagSourceItem(
                    document_id=doc.id,
                    document_title=doc.title,
                    category=doc.category,
                    source=doc.source,
                    excerpt=chunk.chunk_text,
                    similarity=round(sim, 4),
                )
            )

    context_text = "\n\n".join(
        f"【参考{i + 1}：{s.document_title}】\n{s.excerpt}" for i, s in enumerate(sources)
    )
    gateway = AIGateway()
    if not gateway.should_use_mock("chat") and sources:
        sys_prompt = (
            "你是温和严谨的心理健康科普助手。请仅依据提供的知识库参考片段回答用户问题，"
            "语言温暖通俗且严禁给出医疗确诊结论。"
            '仅输出 JSON：{"answer": "150字以内的清晰回答"}'
        )
        user_prompt = f"参考资料：\n{context_text}\n\n用户提问：{question}"
        try:
            ai_res, model_name = await gateway.chat_json(sys_prompt, user_prompt, temperature=0.3)
            return RagQueryOut(
                answer=str(ai_res["answer"]),
                sources=sources,
                model_used=model_name,
                used_ai_mock_engine=False,
                disclaimer=COMPLIANCE_DISCLAIMER,
            )
        except (OpenAIError, ValueError, KeyError, TypeError) as exc:
            logger.warning("RAG 生成调用失败，已切换检索摘要拼装回答: %s", type(exc).__name__)

    if sources:
        top = sources[0]
        mock_answer = (
            f"根据心理科普库《{top.document_title}》建议：\n{top.excerpt}"
            + (f"\n\n此外可参考《{sources[1].document_title}》中的相关方法配合调适。" if len(sources) > 1 else "")
        )
    else:
        mock_answer = "当前知识库暂无匹配资料，建议补充相关科普文档或咨询专业人员。"

    return RagQueryOut(
        answer=mock_answer,
        sources=sources,
        model_used="mock-rag-synthesizer",
        used_ai_mock_engine=True,
        disclaimer=COMPLIANCE_DISCLAIMER,
    )
