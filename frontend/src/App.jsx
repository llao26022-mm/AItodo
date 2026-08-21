// 应用根组件: 组合 Todo 管理与 AI 助手, 持有服务端数据状态
import { useCallback, useEffect, useState } from "react";
import { listTodos, createTodo, updateTodo, deleteTodo } from "./api/todoApi.js";
import TodoForm from "./components/TodoForm.jsx";
import TodoList from "./components/TodoList.jsx";
import AiChat from "./components/AiChat.jsx";
import ErrorBanner from "./components/ErrorBanner.jsx";

// 过滤模式: all / active(未完成) / done(已完成)
const FILTERS = [
  { key: "all", label: "全部" },
  { key: "active", label: "未完成" },
  { key: "done", label: "已完成" },
];

export default function App() {
  const [todos, setTodos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [filter, setFilter] = useState("all");

  // 从服务端拉取列表; 拉取失败展示错误并保留旧数据
  const refresh = useCallback(async () => {
    try {
      setError(null);
      setTodos(await listTodos());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  // 挂载时加载一次
  useEffect(() => {
    refresh();
  }, [refresh]);

  // ---- 各操作: 调 API -> 成功刷新列表, 失败展示错误 ----

  async function handleCreate(title) {
    try {
      setError(null);
      await createTodo(title);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleToggle(id, completed) {
    try {
      setError(null);
      await updateTodo(id, { completed });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleRename(id, title) {
    try {
      setError(null);
      await updateTodo(id, { title });
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(id) {
    try {
      setError(null);
      await deleteTodo(id);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  // 前端本地过滤(数据量小, 避免每个 tab 都发请求)
  const visible = todos.filter((t) =>
    filter === "active" ? !t.completed : filter === "done" ? t.completed : true
  );
  const remaining = todos.filter((t) => !t.completed).length;

  return (
    <div className="layout">
      <main className="panel">
        <h1>AI Todo</h1>
        <ErrorBanner message={error} />
        <TodoForm onCreate={handleCreate} />

        <div className="filter-row">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              className={filter === f.key ? "active" : ""}
              onClick={() => setFilter(f.key)}
            >
              {f.label}
            </button>
          ))}
          <span className="count">{remaining} 项未完成</span>
        </div>

        <TodoList
          todos={visible}
          loading={loading}
          onToggle={handleToggle}
          onRename={handleRename}
          onDelete={handleDelete}
        />
      </main>

      <aside className="side">
        <AiChat onChanged={refresh} />
      </aside>
    </div>
  );
}
