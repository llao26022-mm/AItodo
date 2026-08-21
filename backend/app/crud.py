"""数据访问层(CRUD)。

所有数据库操作集中在这里, 路由层与 AI 服务层只调用, 不直接写查询,
满足 AGENTS 中"数据库操作不散落在业务代码"的要求。
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Todo
from app.schemas import TodoCreate, TodoUpdate


def list_todos(db: Session, completed: bool | None = None) -> list[Todo]:
    """查询 Todo 列表。

    completed=None 返回全部; True/False 只返回对应状态。按创建时间倒序(新的在前)。
    """
    stmt = select(Todo).order_by(Todo.id.desc())
    if completed is not None:
        stmt = stmt.where(Todo.completed == completed)
    return list(db.scalars(stmt).all())


def get_todo(db: Session, todo_id: int) -> Todo | None:
    """按 id 查单个 Todo, 不存在返回 None(由上层转 404)。"""
    return db.get(Todo, todo_id)


def create_todo(db: Session, data: TodoCreate) -> Todo:
    """创建 Todo 并提交, 返回含数据库生成字段(id/时间)的实体。"""
    todo = Todo(title=data.title)
    db.add(todo)
    db.commit()
    db.refresh(todo)  # 重新取回 server_default 生成的 created_at/updated_at
    return todo


def update_todo(db: Session, todo: Todo, data: TodoUpdate) -> Todo:
    """部分更新 Todo: 只覆盖请求中显式传入(exclude_unset)的字段。"""
    changes = data.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(todo, field, value)
    db.commit()
    db.refresh(todo)
    return todo


def delete_todo(db: Session, todo: Todo) -> None:
    """删除 Todo。"""
    db.delete(todo)
    db.commit()
