# AI Todo

Todo 管理 Web 应用 + AI 助手。按 `SPEC/AI todo.md` 实现, 第一、二阶段功能全部完成。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | React 18 + Vite |
| 后端 | FastAPI + SQLAlchemy 2 + Alembic |
| 数据库 | PostgreSQL |
| AI | OpenAI 兼容 LLM API(function calling), Key 只在后端 |

## 目录结构

```
代码/
├── backend/          # FastAPI 后端
│   ├── app/
│   │   ├── main.py        # 应用入口 / CORS / 全局异常
│   │   ├── config.py      # 环境变量配置(pydantic-settings)
│   │   ├── database.py    # engine / 会话 / get_db 依赖
│   │   ├── models.py      # Todo ORM 模型
│   │   ├── schemas.py     # Pydantic 请求/响应契约
│   │   ├── crud.py        # 数据访问层
│   │   ├── routers/       # todos(CRUD) + ai(对话)
│   │   └── services/      # ai_service(LLM 工具调用循环)
│   ├── alembic/           # 数据库迁移
│   └── tests/             # pytest 测试
└── frontend/         # React 前端
    └── src/
        ├── api/           # fetch 封装 + todo/ai 接口
        ├── components/    # TodoForm / TodoList / TodoItem / AiChat / ErrorBanner
        └── __tests__/     # Vitest 测试
```

## 启动

### 1. 数据库

创建 PostgreSQL 库:

```sql
CREATE DATABASE aitodo;
```

### 2. 后端

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements-dev.txt

copy .env.example .env          # 按需修改 DATABASE_URL / AI_API_KEY

alembic upgrade head            # 建表(可回滚: alembic downgrade -1)
uvicorn app.main:app --reload   # http://localhost:8000, 文档 /docs
```

### 3. 前端

```bash
cd frontend
npm install
copy .env.example .env.local    # 默认指向 http://localhost:8000
npm run dev                     # http://localhost:5173
```

## 测试

```bash
# 后端(SQLite 内存库, 不依赖 PostgreSQL; AI 用假客户端, 不调真实 LLM)
cd backend
pytest

# 前端
cd frontend
npm test
```

## 环境变量

后端(`backend/.env`):

| 变量 | 说明 |
|------|------|
| `DATABASE_URL` | PostgreSQL 连接串(必配) |
| `CORS_ORIGINS` | 允许跨域的前端地址, 逗号分隔 |
| `AI_API_KEY` | LLM API Key, 仅后端持有; 为空时 AI 接口返回 503 |
| `AI_BASE_URL` | OpenAI 兼容接口地址, 可换其他服务商 |
| `AI_MODEL` | 模型名 |
| `AI_MAX_TURNS` | AI 工具调用最大轮数(防死循环) |

前端(`frontend/.env.local`):

| 变量 | 说明 |
|------|------|
| `VITE_API_BASE_URL` | 后端地址。API Key 类配置绝不放前端 |

## API 概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/todos?completed=` | 列表(可按状态过滤) |
| POST | `/api/todos` | 创建 |
| GET | `/api/todos/{id}` | 单个, 不存在 404 |
| PATCH | `/api/todos/{id}` | 部分更新(标题 / 完成状态) |
| DELETE | `/api/todos/{id}` | 删除 |
| POST | `/api/ai/chat` | AI 对话: `{message}` → `{reply, actions}` |
| GET | `/api/health` | 健康检查 |

AI 助手流程: 用户自然语言 → LLM function calling → 后端执行
`list_todos / create_todo / update_todo / delete_todo` → 结果回传 LLM → 中文汇报。
每个动作记录在 `actions` 中, 前端展示 AI 做了什么。

## 安全要点

- API Key / 数据库连接只在后端环境变量, `.env` 已 gitignore
- CORS 只放行配置中的前端来源
- 未捕获异常统一 500, 不向前端泄漏堆栈
- 前端展示后端 `detail` 错误信息, 网络错误给可读提示
