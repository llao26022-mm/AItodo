"""Todo 路由: 第一阶段 CRUD 接口。

职责划分: 路由层只做参数校验/状态码/错误转换, 数据库操作全部在 crud.py。
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import TodoCreate, TodoOut, TodoUpdate

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.get("", response_model=list[TodoOut])
def list_todos(
    completed: bool | None = Query(None, description="按完成状态过滤, 不传返回全部"),
    db: Session = Depends(get_db),
) -> list[TodoOut]:
    """查询 Todo 列表, 新创建的排在前面。"""
    return crud.list_todos(db, completed)


@router.post("", response_model=TodoOut, status_code=status.HTTP_201_CREATED)
def create_todo(payload: TodoCreate, db: Session = Depends(get_db)) -> TodoOut:
    """创建 Todo。"""
    return crud.create_todo(db, payload)


@router.get("/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int, db: Session = Depends(get_db)) -> TodoOut:
    """查单个 Todo, 不存在返回 404。"""
    todo = crud.get_todo(db, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo 不存在")
    return todo


@router.patch("/{todo_id}", response_model=TodoOut)
def update_todo(todo_id: int, payload: TodoUpdate, db: Session = Depends(get_db)) -> TodoOut:
    """部分更新 Todo(标题 / 完成状态), 不存在返回 404。"""
    todo = crud.get_todo(db, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo 不存在")
    return crud.update_todo(db, todo, payload)


@router.delete("/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, db: Session = Depends(get_db)) -> None:
    """删除 Todo, 不存在返回 404。"""
    todo = crud.get_todo(db, todo_id)
    if todo is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Todo 不存在")
    crud.delete_todo(db, todo)
