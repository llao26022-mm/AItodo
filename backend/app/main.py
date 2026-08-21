"""FastAPI 应用入口。

表结构由 Alembic 迁移管理, 这里不做 create_all。
启动: uvicorn app.main:app --reload
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import ai, todos


def create_app() -> FastAPI:
    """构建 FastAPI 应用实例。"""
    settings = get_settings()
    app = FastAPI(
        title="AI Todo API",
        version="1.0.0",
        description="Todo 管理 + AI 助手",
    )

    # 前后端分离: 只放行配置里的前端来源
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(todos.router)
    app.include_router(ai.router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict:
        """健康检查, 前端 / 部署探活用。"""
        return {"status": "ok"}

    @app.exception_handler(Exception)
    def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """兜底 500 处理: 不向前端泄漏堆栈, 只给统一提示。"""
        return JSONResponse(status_code=500, content={"detail": "服务器内部错误"})

    return app


app = create_app()
