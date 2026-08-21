"""第二阶段: AI 助手测试。

不依赖真实 LLM: 用假 OpenAI 客户端按脚本返回响应,
验证工具调用循环真正落库(create/update/delete/query)与错误路径。
"""

import json

import pytest

import app.services.ai_service as ai_service
from app.config import get_settings


# ---- 假客户端: 模拟 openai SDK 的响应结构 ----


class FakeFunction:
    """对应 openai 的 tool_call.function(name + JSON 字符串参数)。"""

    def __init__(self, name: str, arguments: str):
        self.name = name
        self.arguments = arguments


class FakeToolCall:
    """对应 openai 的 tool_call(id + function)。"""

    def __init__(self, call_id: str, name: str, arguments: dict):
        self.id = call_id
        self.function = FakeFunction(name, json.dumps(arguments))


class FakeMessage:
    """对应 openai 的 choice.message(content + tool_calls)。"""

    def __init__(self, content: str | None = None, tool_calls: list | None = None):
        self.content = content
        self.tool_calls = tool_calls


class FakeChoice:
    def __init__(self, message: FakeMessage):
        self.message = message


class FakeResponse:
    def __init__(self, message: FakeMessage):
        self.choices = [FakeChoice(message)]


class FakeCompletions:
    """按脚本顺序返回预置响应。"""

    def __init__(self, responses: list):
        self._responses = responses
        self._index = 0

    def create(self, **kwargs):
        resp = self._responses[self._index]
        self._index += 1
        return resp


class _Chat:
    def __init__(self, responses: list):
        self.completions = FakeCompletions(responses)


class FakeClient:
    """接口与 openai.OpenAI 兼容: client.chat.completions.create(...)。"""

    def __init__(self, responses: list):
        self.chat = _Chat(responses)


@pytest.fixture
def enable_ai(monkeypatch):
    """配置假 Key 并把 ai_service 里的 OpenAI 类替换成假客户端工厂。

    用法: enable_ai([FakeResponse(...), ...]) 后调用 /api/ai/chat。
    """
    settings = get_settings()
    monkeypatch.setattr(settings, "ai_api_key", "test-key")

    def _install(responses: list):
        monkeypatch.setattr(ai_service, "OpenAI", lambda **kwargs: FakeClient(responses))

    return _install


class TestAiChat:
    def test_not_configured_returns_503(self, client, monkeypatch):
        """异常: 未配置 AI_API_KEY 时返回 503。"""
        settings = get_settings()
        monkeypatch.setattr(settings, "ai_api_key", "")
        resp = client.post("/api/ai/chat", json={"message": "帮我建一条待办"})
        assert resp.status_code == 503

    def test_plain_reply_without_tools(self, client, enable_ai):
        """正常: 无需工具时直接返回文本回复。"""
        enable_ai([FakeResponse(FakeMessage(content="你好! 有什么可以帮你?"))])
        resp = client.post("/api/ai/chat", json={"message": "你好"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["reply"] == "你好! 有什么可以帮你?"
        assert body["actions"] == []

    def test_ai_creates_todo(self, client, enable_ai):
        """正常: AI 调用 create_todo 后数据真实落库。"""
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("call_1", "create_todo", {"title": "写周报"})])),
            FakeResponse(FakeMessage(content="已为你创建待办: 写周报")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "帮我加一条待办: 写周报"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["reply"] == "已为你创建待办: 写周报"
        assert len(body["actions"]) == 1
        assert body["actions"][0]["tool"] == "create_todo"
        # 落库验证
        assert client.get("/api/todos").json()[0]["title"] == "写周报"

    def test_ai_lists_todos(self, client, enable_ai):
        """正常: AI 调用 list_todos 并把结果带回回复。"""
        client.post("/api/todos", json={"title": "买牛奶"})
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("call_1", "list_todos", {})])),
            FakeResponse(FakeMessage(content="你目前有 1 条待办: 买牛奶")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "我现在有哪些待办?"})
        body = resp.json()
        # 工具结果应为 JSON 序列化的待办列表
        action_result = json.loads(body["actions"][0]["result"])
        assert action_result[0]["title"] == "买牛奶"
        assert body["reply"] == "你目前有 1 条待办: 买牛奶"

    def test_ai_updates_todo(self, client, enable_ai):
        """正常: AI 调用 update_todo 修改完成状态。"""
        todo_id = client.post("/api/todos", json={"title": "买牛奶"}).json()["id"]
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("call_1", "update_todo", {"id": todo_id, "completed": True})])),
            FakeResponse(FakeMessage(content="已把「买牛奶」标记为完成")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "买牛奶买完了, 帮我打勾"})
        assert resp.status_code == 200
        assert client.get(f"/api/todos/{todo_id}").json()["completed"] is True

    def test_ai_deletes_todo(self, client, enable_ai):
        """正常: AI 调用 delete_todo 删除待办。"""
        todo_id = client.post("/api/todos", json={"title": "取消的聚会"}).json()["id"]
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("call_1", "delete_todo", {"id": todo_id})])),
            FakeResponse(FakeMessage(content="已删除该待办")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "帮我删掉取消的聚会"})
        assert resp.status_code == 200
        assert client.get(f"/api/todos/{todo_id}").status_code == 404

    def test_ai_update_missing_todo_reports_error(self, client, enable_ai):
        """异常: AI 更新不存在的 id, 工具结果回传错误文本, 对话不中断。"""
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("call_1", "update_todo", {"id": 9999, "completed": True})])),
            FakeResponse(FakeMessage(content="没有找到这条待办")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "把第 9999 条完成"})
        assert resp.status_code == 200
        assert "不存在" in resp.json()["actions"][0]["result"]

    def test_ai_multi_tool_calls_in_one_turn(self, client, enable_ai):
        """边界: 同一轮返回多个工具调用, 逐个执行。"""
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[
                FakeToolCall("call_1", "create_todo", {"title": "任务A"}),
                FakeToolCall("call_2", "create_todo", {"title": "任务B"}),
            ])),
            FakeResponse(FakeMessage(content="已创建 2 条待办")),
        ])
        resp = client.post("/api/ai/chat", json={"message": "帮我建两条待办: 任务A 和 任务B"})
        assert resp.status_code == 200
        assert len(resp.json()["actions"]) == 2
        titles = {t["title"] for t in client.get("/api/todos").json()}
        assert titles == {"任务A", "任务B"}

    def test_empty_message_rejected(self, client):
        """异常: 空消息被请求校验拒绝, 422。"""
        resp = client.post("/api/ai/chat", json={"message": ""})
        assert resp.status_code == 422


class TestAiServiceLoop:
    def test_max_turns_guard(self, client, enable_ai):
        """边界: LLM 一直要求调用工具时, 达到轮数上限后安全退出。"""
        settings = get_settings()
        enable_ai([
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("c1", "list_todos", {})])),
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("c2", "list_todos", {})])),
            FakeResponse(FakeMessage(tool_calls=[FakeToolCall("c3", "list_todos", {})])),  # 超限, 不应执行
        ])
        with pytest.MonkeyPatch.context() as mp:
            mp.setattr(settings, "ai_max_turns", 2)
            resp = client.post("/api/ai/chat", json={"message": "列一下"})
        assert resp.status_code == 200
        assert "处理步骤过多" in resp.json()["reply"]
        assert len(resp.json()["actions"]) == 2  # 第三轮未执行

    def test_llm_api_error_wrapped(self, client, enable_ai):
        """异常: LLM 接口抛错时包装为 502, 不暴露堆栈。"""

        class _BrokenCompletions:
            def create(self, **kwargs):
                raise RuntimeError("connection refused")

        class _BrokenClient:
            def __init__(self):
                self.chat = type("C", (), {"completions": _BrokenCompletions()})()

        enable_ai([])
        import app.services.ai_service as svc

        original = svc.OpenAI
        svc.OpenAI = lambda **kwargs: _BrokenClient()
        try:
            resp = client.post("/api/ai/chat", json={"message": "你好"})
        finally:
            svc.OpenAI = original
        assert resp.status_code == 502
        assert "AI 服务调用失败" in resp.json()["detail"]
