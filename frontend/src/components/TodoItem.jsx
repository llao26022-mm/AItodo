// 单条 Todo: 完成勾选 / 行内编辑标题 / 删除
import { useState } from "react";

/**
 * props:
 *   todo:      Todo 对象
 *   onToggle:  async (id, completed) => void
 *   onRename:  async (id, title) => void
 *   onDelete:  async (id) => void
 */
export default function TodoItem({ todo, onToggle, onRename, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(todo.title);

  // 进入编辑模式, 草稿重置为当前标题
  function startEdit() {
    setDraft(todo.title);
    setEditing(true);
  }

  // 保存编辑: 空标题忽略, 标题变化才请求
  async function saveEdit() {
    const trimmed = draft.trim();
    if (!trimmed) return;
    if (trimmed !== todo.title) await onRename(todo.id, trimmed);
    setEditing(false);
  }

  function handleEditKeyDown(event) {
    if (event.key === "Enter") saveEdit();
    if (event.key === "Escape") setEditing(false);
  }

  return (
    <li className={`todo-item ${todo.completed ? "done" : ""}`}>
      <input
        type="checkbox"
        checked={todo.completed}
        onChange={() => onToggle(todo.id, !todo.completed)}
        aria-label={`完成 ${todo.title}`}
      />

      {editing ? (
        // 编辑态: 输入框 + 保存
        <>
          <input
            className="edit-input"
            type="text"
            value={draft}
            autoFocus
            maxLength={255}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={handleEditKeyDown}
            aria-label="编辑标题"
          />
          <button className="btn-save" onClick={saveEdit}>
            保存
          </button>
        </>
      ) : (
        // 展示态: 标题 + 编辑 / 删除按钮
        <>
          <span className="todo-title" onDoubleClick={startEdit}>
            {todo.title}
          </span>
          <button className="btn-edit" onClick={startEdit}>
            编辑
          </button>
          <button className="btn-delete" onClick={() => onDelete(todo.id)}>
            删除
          </button>
        </>
      )}
    </li>
  );
}
