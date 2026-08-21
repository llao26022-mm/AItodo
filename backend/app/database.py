"""数据库连接与会话管理。

engine:   进程级连接池
SessionLocal: 会话工厂
get_db:   FastAPI 依赖, 每个请求一个会话, 请求结束自动关闭
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# pool_pre_ping: 取连接前先探活, 避免数据库重启后拿到死连接
engine = create_engine(settings.database_url, pool_pre_ping=True)

# autoflush=False: 显式 commit/flush, 行为可预期
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """所有 ORM 模型的声明基类。"""


def get_db() -> Generator[Session, None, None]:
    """FastAPI 依赖: 提供请求级数据库会话, finally 保证释放。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
