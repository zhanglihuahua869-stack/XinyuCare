from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.file_validator import validate_uploaded_media
from app.core.response import ApiResponse, ok
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.assessment import (
    AssessmentOut,
    AssessmentPageOut,
    FusionAssessmentRequest,
    ModalityAnalysisOut,
    ScaleChatTurnOut,
    ScaleChatTurnRequest,
    ScaleRecordOut,
    ScaleSubmitRequest,
    ScaleTemplateOut,
)
from app.services.fusion_service import create_fusion_assessment, list_user_assessments
from app.services.multimodal_service import (
    analyze_expression_image,
    analyze_htp_drawing,
    analyze_voice_recording,
)
from app.services.scale_service import (
    get_scale_templates,
    guide_scale_chat_turn,
    save_scale_record,
)

router = APIRouter(prefix="/assessments", tags=["多模态心理检测与评估"])


@router.get("/scales", response_model=ApiResponse[list[ScaleTemplateOut]])
async def list_scale_templates(
    _current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[list[ScaleTemplateOut]]:
    """获取标准化心理量表模板（PHQ-9 / GAD-7）。"""
    return ok(get_scale_templates())


@router.post("/scales/submit", response_model=ApiResponse[ScaleRecordOut])
async def submit_scale(
    payload: ScaleSubmitRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ScaleRecordOut]:
    """提交标准化量表答案并返回客观分级结果。"""
    rec, max_score = await save_scale_record(
        db, current_user.id, payload.scale_code, payload.answers
    )
    return ok(
        ScaleRecordOut(
            id=rec.id,
            scale_code=rec.scale_code,  # type: ignore[arg-type]
            scale_name=rec.scale_name,
            total_score=rec.total_score,
            max_score=max_score,
            severity_level=rec.severity_level,
            interpretation=rec.interpretation,
            created_at=rec.created_at,
        )
    )


@router.post("/scales/chat-turn", response_model=ApiResponse[ScaleChatTurnOut])
async def chat_guide_scale(
    payload: ScaleChatTurnRequest,
    _current_user: Annotated[User, Depends(get_current_user)],
) -> ApiResponse[ScaleChatTurnOut]:
    """AI 对话式引导量表作答，返回共情回复与建议分值。"""
    res = await guide_scale_chat_turn(
        payload.scale_code, payload.current_step, payload.user_message
    )
    return ok(res)


@router.post("/expression", response_model=ApiResponse[ModalityAnalysisOut])
async def upload_expression_image(
    _current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
) -> ApiResponse[ModalityAnalysisOut]:
    """上传面部表情图片并执行情绪线索分析。"""
    raw_bytes = await file.read()
    ext = validate_uploaded_media(file.filename, file.content_type, raw_bytes, "image")
    mime = file.content_type or f"image/{ext.lstrip('.')}"
    return ok(await analyze_expression_image(raw_bytes, mime))


@router.post("/htp", response_model=ApiResponse[ModalityAnalysisOut])
async def upload_htp_drawing(
    _current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
) -> ApiResponse[ModalityAnalysisOut]:
    """上传 HTP（房树人）绘画作品并执行投射线索解析。"""
    raw_bytes = await file.read()
    ext = validate_uploaded_media(file.filename, file.content_type, raw_bytes, "image")
    mime = file.content_type or f"image/{ext.lstrip('.')}"
    return ok(await analyze_htp_drawing(raw_bytes, mime))


@router.post("/voice", response_model=ApiResponse[ModalityAnalysisOut])
async def upload_voice_audio(
    _current_user: Annotated[User, Depends(get_current_user)],
    file: UploadFile = File(...),
) -> ApiResponse[ModalityAnalysisOut]:
    """上传语音倾诉音频并执行 ASR 转写与情绪提取。"""
    raw_bytes = await file.read()
    ext = validate_uploaded_media(file.filename, file.content_type, raw_bytes, "audio")
    safe_name = f"voice_input{ext}"
    return ok(await analyze_voice_recording(raw_bytes, safe_name))


@router.post("/fusion", response_model=ApiResponse[AssessmentOut])
async def run_fusion_assessment(
    payload: FusionAssessmentRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[AssessmentOut]:
    """发起多模态与近期手环体征联合融合评估。"""
    result = await create_fusion_assessment(db, current_user.id, payload)
    return ok(result, message="融合评估报告已生成")


@router.get("/history", response_model=ApiResponse[AssessmentPageOut])
async def get_assessment_history(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, alias="pageSize", ge=1, le=50),
) -> ApiResponse[AssessmentPageOut]:
    """分页查询个人历史多模态评估报告。"""
    total, items = await list_user_assessments(db, current_user.id, page, page_size)
    return ok(AssessmentPageOut(total=total, page=page, page_size=page_size, items=items))
