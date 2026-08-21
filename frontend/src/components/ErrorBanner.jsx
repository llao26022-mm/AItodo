// 可关闭的错误提示条
import { useState } from "react";

/**
 * props:
 *   message: 错误文本; 传 null 隐藏
 */
export default function ErrorBanner({ message }) {
  // 关闭后本地记住, 避免同一 message 未变化时重复弹出
  const [dismissed, setDismissed] = useState(null);

  if (!message || dismissed === message) return null;

  return (
    <div className="error-banner" role="alert">
      <span>{message}</span>
      <button onClick={() => setDismissed(message)} aria-label="关闭错误提示">
        ×
      </button>
    </div>
  );
}
