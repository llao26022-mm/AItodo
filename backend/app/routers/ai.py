"""AI 路由(第二阶段): 对话入口。"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AiAction, AiChatRequest, AiChatResponse
from app.services.ai_service import AiError, AiNotConfiguredError, chat_with_ai

router = APIRouter(prefix="/api/ai", tags=["ai"])


@router.post("/chat", response_model=AiChatResponse)
def ai_chat(payload: AiChatRequest, db: Session = Depends(get_db)) -> AiChatResponse:
    """接收用户自然语言指令, 由 AI 通过工具操作 Todo 并返回汇报。"""
    try:
        reply, actions = chat_with_ai(db, payload.message)
    except AiNotConfiguredError:
        # 未配置 Key: 服务端配置问题, 503
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI 服务未配置, 请在 backend/.env 中设置 AI_API_KEY",
        ) from None
    except AiError as exc:
        # LLM 调用失败: 上游问题, 502
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI 服务调用失败: {exc}",
        ) from None
    return AiChatResponse(reply=reply, actions=[AiAction(**a) for a in actions])
