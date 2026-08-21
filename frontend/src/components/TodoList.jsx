// Todo 列表: 渲染集合 + 空状态提示
import TodoItem from "./TodoItem.jsx";

/**
 * props:
 *   todos:    Todo 数组
 *   loading:  是否加载中
 *   onToggle / onRename / onDelete: 同 TodoItem, 透传
 */
export default function TodoList({ todos, loading, onToggle, onRename, onDelete }) {
  if (loading) return <p className="hint">加载中...</p>;

  if (todos.length === 0)
    return <p className="hint empty">还没有待办, 添加一条或让 AI 帮你安排</p>;

  return (
    <ul className="todo-list">
      {todos.map((todo) => (
        <TodoItem
          key={todo.id}
          todo={todo}
          onToggle={onToggle}
          onRename={onRename}
          onDelete={onDelete}
        />
      ))}
    </ul>
  );
}
