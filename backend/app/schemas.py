"""Pydantic 模型: API 请求 / 响应的数据契约。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TodoCreate(BaseModel):
    """创建 Todo 请求体。"""

    title: str = Field(..., min_length=1, max_length=255, description="待办标题, 非空, 最长 255")


class TodoUpdate(BaseModel):
    """修改 Todo 请求体。字段全部可选, 支持部分更新(PATCH 语义)。"""

    title: str | None = Field(None, min_length=1, max_length=255, description="新标题, 传 null 表示不改")
    completed: bool | None = Field(None, description="完成状态, 传 null 表示不改")


class TodoOut(BaseModel):
    """Todo 响应体。"""

    model_config = ConfigDict(from_attributes=True)  # 允许直接从 ORM 对象构造

    id: int
    title: str
    completed: bool
    created_at: datetime
    updated_at: datetime


class AiChatRequest(BaseModel):
    """AI 助手对话请求体(第二阶段)。"""

    message: str = Field(..., min_length=1, max_length=2000, description="用户自然语言指令")


class AiAction(BaseModel):
    """AI 执行过的一次工具调用记录, 用于前端展示 AI 做了什么。"""

    tool: str
    arguments: dict
    result: str


class AiChatResponse(BaseModel):
    """AI 助手对话响应体。"""

    reply: str
    actions: list[AiAction] = []
