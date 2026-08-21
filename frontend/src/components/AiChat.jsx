// AI 助手侧栏(第二阶段): 自然语言对话 + 展示 AI 执行过的操作
import { useRef, useState } from "react";
import { chatWithAi } from "../api/aiApi.js";

// 工具名到中文标签的映射, 展示用
const TOOL_LABELS = {
  create_todo: "创建",
  update_todo: "修改",
  delete_todo: "删除",
  list_todos: "查询",
};

/**
 * props:
 *   onChanged: () => void, AI 增删改过待办后通知 App 刷新列表
 */
export default function AiChat({ onChanged }) {
  const [messages, setMessages] = useState([]); // { role: "user"|"ai", text, actions? }
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const listRef = useRef(null); // 用于滚动到底部

  // 发送指令: 追加用户消息 -> 调接口 -> 追加 AI 回复; 出错也进对话流
  async function handleSend(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text || sending) return;

    setMessages((prev) => [...prev, { role: "user", text }]);
    setInput("");
    setSending(true);
    try {
      const data = await chatWithAi(text);
      setMessages((prev) => [...prev, { role: "ai", text: data.reply, actions: data.actions }]);
      // AI 有实际动作时刷新主列表
      if (data.actions?.length > 0) onChanged?.();
    } catch (err) {
      setMessages((prev) => [...prev, { role: "ai", text: `出错了: ${err.message}` }]);
    } finally {
      setSending(false);
      // 等渲染完成后滚到最新消息
      requestAnimationFrame(() => listRef.current?.scrollTo({ top: 1e9 }));
    }
  }

  return (
    <section className="ai-chat">
      <h2>AI 助手</h2>
      <div className="ai-messages" ref={listRef}>
        {messages.length === 0 && (
          <p className="hint">试试: 「帮我加一条待办: 明早九点开会」或「我有哪些未完成的?」</p>
        )}
        {messages.map((msg, i) => (
          <div key={i} className={`ai-msg ${msg.role}`}>
            <div className="ai-msg-text">{msg.text}</div>
            {/* 展示 AI 执行过的操作明细 */}
            {msg.actions?.length > 0 && (
              <ul className="ai-actions">
                {msg.actions.map((a, j) => (
                  <li key={j}>
                    [{TOOL_LABELS[a.tool] || a.tool}] {a.result}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
        {sending && <p className="hint">AI 处理中...</p>}
      </div>
      <form className="ai-input-row" onSubmit={handleSend}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="告诉 AI 要做什么"
          maxLength={2000}
          aria-label="AI 指令"
          disabled={sending}
        />
        <button type="submit" disabled={sending || !input.trim()}>
          发送
        </button>
      </form>
    </section>
  );
}
