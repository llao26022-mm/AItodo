// AI 助手 API 封装: 对应后端 /api/ai/chat
import { request } from "./client.js";

/**
 * 发送自然语言指令给 AI 助手。
 * 返回 { reply: string, actions: [{ tool, arguments, result }] }
 */
export function chatWithAi(message) {
  return request("/api/ai/chat", { method: "POST", body: JSON.stringify({ message }) });
}
