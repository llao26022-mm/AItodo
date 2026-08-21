// Vitest 全局 setup: 注册 jest-dom 匹配器 + 每个用例后清理渲染
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
});
