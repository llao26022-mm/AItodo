"""第一阶段验收: Todo CRUD 接口测试。

覆盖: 正常情况 / 异常情况(404, 422) / 边界情况(过滤, 部分更新)。
"""


class TestCreateTodo:
    def test_create_returns_201_and_body(self, client):
        """正常: 创建成功返回 201 与完整字段。"""
        resp = client.post("/api/todos", json={"title": "买牛奶"})
        assert resp.status_code == 201
        body = resp.json()
        assert body["id"] == 1
        assert body["title"] == "买牛奶"
        assert body["completed"] is False  # 默认未完成
        assert body["created_at"] and body["updated_at"]  # 数据库生成

    def test_create_empty_title_rejected(self, client):
        """异常: 空标题被 Pydantic 拒绝, 422。"""
        resp = client.post("/api/todos", json={"title": ""})
        assert resp.status_code == 422

    def test_create_missing_title_rejected(self, client):
        """异常: 缺少 title 字段, 422。"""
        resp = client.post("/api/todos", json={})
        assert resp.status_code == 422


class TestListAndGet:
    def test_list_returns_all_desc(self, client):
        """正常: 列表返回全部, 新创建的在前。"""
        client.post("/api/todos", json={"title": "第一条"})
        client.post("/api/todos", json={"title": "第二条"})
        resp = client.get("/api/todos")
        assert resp.status_code == 200
        titles = [t["title"] for t in resp.json()]
        assert titles == ["第二条", "第一条"]

    def test_list_filter_completed(self, client):
        """边界: completed 过滤只返回对应状态。"""
        client.post("/api/todos", json={"title": "未完成项"})
        resp = client.post("/api/todos", json={"title": "将被完成"})
        todo_id = resp.json()["id"]
        client.patch(f"/api/todos/{todo_id}", json={"completed": True})

        resp = client.get("/api/todos", params={"completed": True})
        assert [t["title"] for t in resp.json()] == ["将被完成"]

        resp = client.get("/api/todos", params={"completed": False})
        assert [t["title"] for t in resp.json()] == ["未完成项"]

    def test_get_existing(self, client):
        """正常: 按 id 查单个。"""
        resp = client.post("/api/todos", json={"title": "买牛奶"})
        todo_id = resp.json()["id"]
        resp = client.get(f"/api/todos/{todo_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "买牛奶"

    def test_get_missing_404(self, client):
        """异常: id 不存在返回 404。"""
        resp = client.get("/api/todos/9999")
        assert resp.status_code == 404
        assert resp.json()["detail"] == "Todo 不存在"


class TestUpdateTodo:
    def test_update_title_keeps_completed(self, client):
        """正常: 只改标题, completed 不受影响。"""
        resp = client.post("/api/todos", json={"title": "旧标题"})
        todo_id = resp.json()["id"]
        resp = client.patch(f"/api/todos/{todo_id}", json={"title": "新标题"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["title"] == "新标题"
        assert body["completed"] is False

    def test_complete_todo(self, client):
        """正常: 完成 Todo(completed=true)。"""
        resp = client.post("/api/todos", json={"title": "买牛奶"})
        todo_id = resp.json()["id"]
        resp = client.patch(f"/api/todos/{todo_id}", json={"completed": True})
        assert resp.status_code == 200
        assert resp.json()["completed"] is True

    def test_update_missing_404(self, client):
        """异常: 更新不存在的 id 返回 404。"""
        resp = client.patch("/api/todos/9999", json={"title": "新标题"})
        assert resp.status_code == 404


class TestDeleteTodo:
    def test_delete_then_404(self, client):
        """正常: 删除成功 204, 再访问 404。"""
        resp = client.post("/api/todos", json={"title": "待删除"})
        todo_id = resp.json()["id"]
        resp = client.delete(f"/api/todos/{todo_id}")
        assert resp.status_code == 204
        assert resp.content == b""  # 204 无响应体
        assert client.get(f"/api/todos/{todo_id}").status_code == 404

    def test_delete_missing_404(self, client):
        """异常: 删除不存在的 id 返回 404。"""
        resp = client.delete("/api/todos/9999")
        assert resp.status_code == 404


class TestPersistence:
    def test_data_survives_across_requests(self, client):
        """第一阶段验收: 数据落库, 多次请求间仍存在。"""
        client.post("/api/todos", json={"title": "持久化验证"})
        resp = client.get("/api/todos")
        assert any(t["title"] == "持久化验证" for t in resp.json())
