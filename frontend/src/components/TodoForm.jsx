// 新建 Todo 表单: 受控输入 + 非空校验
import { useState } from "react";

/**
 * props:
 *   onCreate: async (title) => void, 由 App 处理 API 调用与刷新
 */
export default function TodoForm({ onCreate }) {
  const [title, setTitle] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // 提交: 阻止默认刷新, 校验非空, 成功后清空输入框
  async function handleSubmit(event) {
    event.preventDefault();
    const trimmed = title.trim();
    if (!trimmed || submitting) return;
    setSubmitting(true);
    try {
      await onCreate(trimmed);
      setTitle("");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="todo-form" onSubmit={handleSubmit}>
      <input
        type="text"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="要做点什么?"
        maxLength={255}
        aria-label="待办标题"
      />
      <button type="submit" disabled={submitting || !title.trim()}>
        添加
      </button>
    </form>
  );
}
