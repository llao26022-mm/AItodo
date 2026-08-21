// HTTP 基础封装: 统一地址、JSON 解析、错误提取

// 后端地址来自环境变量, 本地开发默认 http://localhost:8000
const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

/**
 * 发起请求并统一处理错误。
 * 非 2xx 时抛出 Error, message 取后端返回的 detail(无则给状态码),
 * 上层组件 catch 后直接展示给用户。
 */
async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    // 网络层失败(后端未启动 / 断网)
    throw new Error("无法连接服务器, 请确认后端已启动");
  }

  // 204 无响应体, 直接返回 null
  if (response.status === 204) return null;

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    // FastAPI 422 校验错误是数组结构, 取第一条信息
    const message = Array.isArray(detail)
      ? detail[0]?.msg || "请求参数错误"
      : detail || `请求失败 (${response.status})`;
    throw new Error(message);
  }
  return data;
}

export { request, API_BASE };
