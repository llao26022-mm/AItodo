"""pytest 共享 fixture。

用 SQLite 内存库替代 PostgreSQL: 测试不依赖外部数据库, 速度快且可重复。
每个测试拿到干净表 + 独立会话。
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# StaticPool: 单连接复用, 保证 :memory: 库在所有会话间共享
test_engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)

# 在内存库上建出全部表
Base.metadata.create_all(bind=test_engine)


def override_get_db():
    """替换应用里的 get_db 依赖, 指向测试库会话。"""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def clean_todos_table():
    """每个测试自动清空 todos 表, 保证用例互不污染。"""
    from app.models import Todo

    with TestingSessionLocal() as db:
        db.query(Todo).delete()
        db.commit()
    yield


@pytest.fixture
def client() -> TestClient:
    """FastAPI 测试客户端。"""
    return TestClient(app)
