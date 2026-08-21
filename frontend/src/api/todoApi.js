// Todo API 封装: 对应后端 /api/todos
import { request } from "./client.js";

/** 获取 Todo 列表; completed 传 true/false 过滤, 不传返回全部 */
export function listTodos(completed = undefined) {
  const params = completed === undefined ? "" : `?completed=${completed}`;
  return request(`/api/todos${params}`);
}

/** 创建 Todo */
export function createTodo(title) {
  return request("/api/todos", { method: "POST", body: JSON.stringify({ title }) });
}

/** 部分更新 Todo(标题 / 完成状态) */
export function updateTodo(id, changes) {
  return request(`/api/todos/${id}`, { method: "PATCH", body: JSON.stringify(changes) });
}

/** 删除 Todo */
export function deleteTodo(id) {
  return request(`/api/todos/${id}`, { method: "DELETE" });
}
