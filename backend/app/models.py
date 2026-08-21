"""ORM 模型: Todo 表结构。"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Todo(Base):
    """待办事项表。

    字段与 SPEC 一致: id / title / completed / created_at / updated_at
    """

    __tablename__ = "todos"

    # 自增主键
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # 标题, 必填, 不允许为空字符串(由 Pydantic 层校验)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    # 是否完成, 默认未完成
    completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    # 创建/更新时间, 由数据库生成(带时区), 避免应用服务器时钟不一致
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),  # 行更新时数据库自动刷新
    )
