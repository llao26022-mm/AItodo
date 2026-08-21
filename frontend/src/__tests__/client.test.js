// client.js 错误处理测试: mock 全局 fetch
import { afterEach, describe, expect, it, vi } from "vitest";
import { request } from "../api/client.js";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("request", () => {
  it("2xx 返回解析后的 JSON", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: () => Promise.resolve({ status: "ok" }),
      })
    );
    await expect(request("/api/health")).resolves.toEqual({ status: "ok" });
  });

  it("204 返回 null", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({ ok: true, status: 204 })
    );
    await expect(request("/api/todos/1")).resolves.toBeNull();
  });

  it("非 2xx 抛出后端 detail 文本", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        json: () => Promise.resolve({ detail: "Todo 不存在" }),
      })
    );
    await expect(request("/api/todos/9")).rejects.toThrow("Todo 不存在");
  });

  it("422 校验错误取第一条 msg", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 422,
        json: () => Promise.resolve({ detail: [{ msg: "String should have at least 1 character" }] }),
      })
    );
    await expect(request("/api/todos")).rejects.toThrow(
      "String should have at least 1 character"
    );
  });

  it("网络失败抛可读错误", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("fetch failed")));
    await expect(request("/api/todos")).rejects.toThrow("无法连接服务器, 请确认后端已启动");
  });
});
