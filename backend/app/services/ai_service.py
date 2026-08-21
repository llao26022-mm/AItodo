"""AI 助手服务(第二阶段)。

流程: 用户自然语言 -> LLM(OpenAI 兼容接口 + function calling)
      -> LLM 决定调用哪个工具 -> 本地执行 CRUD -> 结果回传 LLM -> 最终回复。

API Key 只存在于后端环境变量, 前端永远接触不到。
"""

import json
from datetime import datetime

from openai import OpenAI
from sqlalchemy.orm import Session

from app import crud
from app.config import get_settings
from app.schemas import TodoCreate, TodoUpdate, TodoOut


class AiError(Exception):
    """AI 服务调用失败的通用异常, 由路由层转成 502。"""


class AiNotConfiguredError(AiError):
    """未配置 AI_API_KEY, 由路由层转成 503。"""


# 交给 LLM 的工具定义(OpenAI function calling 格式), 与 _execute_tool 一一对应
TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "list_todos",
            "description": "查询待办事项列表。可按完成状态过滤。",
            "parameters": {
                "type": "object",
                "properties": {
                    "completed": {
                        "type": "boolean",
                        "description": "过滤条件: true 只看已完成, false 只看未完成, 不传返回全部",
                    }
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_todo",
            "description": "创建一条新的待办事项。",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "待办标题, 必填"}
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_todo",
            "description": "修改待办事项的标题或完成状态。",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "待办 id, 必填"},
                    "title": {"type": "string", "description": "新标题, 可选"},
                    "completed": {"type": "boolean", "description": "完成状态, 可选"},
                },
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_todo",
            "description": "删除一条待办事项。",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "待办 id, 必填"}
                },
                "required": ["id"],
            },
        },
    },
]

# 系统提示词: 约束 AI 的角色与行为
SYSTEM_PROMPT = (
    "你是 AI Todo 应用里的待办事项助手。当前时间: {now}。"
    "用户会用自然语言要求创建/修改/删除/查询待办, 你必须通过提供的工具完成, "
    "不要凭空编造数据; 需要数据时先调用 list_todos。操作完成后用简体中文简要汇报结果。"
)


def _execute_tool(db: Session, name: str, arguments: dict) -> str:
    """执行 LLM 选择的工具, 返回字符串结果回传给 LLM。

    单个工具失败不抛出中断整个对话, 而是把错误文本回传, 让 LLM 向用户解释。
    """
    try:
        if name == "list_todos":
            todos = crud.list_todos(db, arguments.get("completed"))
            # 序列化成紧凑 JSON, 便于 LLM 阅读
            return json.dumps([TodoOut.model_validate(t).model_dump(mode="json") for t in todos], ensure_ascii=False)

        if name == "create_todo":
            todo = crud.create_todo(db, TodoCreate(title=arguments["title"]))
            return f"已创建待办 #{todo.id}: {todo.title}"

        if name == "update_todo":
            todo = crud.get_todo(db, arguments["id"])
            if todo is None:
                return f"待办 #{arguments['id']} 不存在"
            updated = crud.update_todo(db, todo, TodoUpdate(**{k: v for k, v in arguments.items() if k != "id"}))
            return f"已更新待办 #{updated.id}: {updated.title} (completed={updated.completed})"

        if name == "delete_todo":
            todo = crud.get_todo(db, arguments["id"])
            if todo is None:
                return f"待办 #{arguments['id']} 不存在"
            crud.delete_todo(db, todo)
            return f"已删除待办 #{arguments['id']}"

        return f"未知工具: {name}"

    except Exception as exc:  # 参数缺失 / 数据库异常等, 全部转成可读文本
        return f"工具执行失败: {exc}"


def chat_with_ai(
    db: Session, message: str, client: OpenAI | None = None
) -> tuple[str, list[dict]]:
    """AI 对话主循环。

    参数:
        db:     数据库会话(由路由层依赖注入)
        message: 用户输入的自然语言
        client: OpenAI 客户端; 传 None 时按配置新建, 测试可注入假客户端

    返回:
        (最终回复文本, 工具调用记录列表)
    """
    settings = get_settings()

    # client 未注入时走真实配置
    if client is None:
        if not settings.ai_enabled:
            raise AiNotConfiguredError("AI_API_KEY 未配置")
        client = OpenAI(api_key=settings.ai_api_key, base_url=settings.ai_base_url)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(now=datetime.now().isoformat(timespec="minutes"))},
        {"role": "user", "content": message},
    ]
    actions: list[dict] = []

    # 最多 N 轮工具调用, 防止 LLM 死循环
    for _ in range(settings.ai_max_turns):
        try:
            response = client.chat.completions.create(
                model=settings.ai_model,
                messages=messages,
                tools=TOOL_SPECS,
            )
        except AiError:
            raise
        except Exception as exc:  # openai 库的网络/认证等异常统一包装
            raise AiError(str(exc)) from exc

        choice = response.choices[0]
        assistant_message = choice.message

        # LLM 请求调用工具: 逐个执行, 结果以 role=tool 回传, 进入下一轮
        if assistant_message.tool_calls:
            messages.append(assistant_message)
            for tool_call in assistant_message.tool_calls:
                try:
                    arguments = json.loads(tool_call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                result = _execute_tool(db, tool_call.function.name, arguments)
                actions.append(
                    {"tool": tool_call.function.name, "arguments": arguments, "result": result}
                )
                messages.append(
                    {"role": "tool", "tool_call_id": tool_call.id, "content": result}
                )
            continue

        # 没有工具调用 = 最终回复
        return assistant_message.content or "", actions

    return "抱歉, 本次指令的处理步骤过多, 请拆分后再试。", actions
