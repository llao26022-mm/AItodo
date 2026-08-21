// App 组件测试: mock API 模块, 验证渲染与交互链路
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi, beforeEach } from "vitest";

// mock 掉整个 todoApi 模块, 组件测试不依赖真实后端
vi.mock("../api/todoApi.js", () => ({
  listTodos: vi.fn(),
  createTodo: vi.fn(),
  updateTodo: vi.fn(),
  deleteTodo: vi.fn(),
}));

import App from "../App.jsx";
import { listTodos, createTodo, updateTodo, deleteTodo } from "../api/todoApi.js";

// 构造测试用 Todo 数据
const makeTodo = (id, title, completed = false) => ({
  id,
  title,
  completed,
  created_at: "2026-08-21T10:00:00+08:00",
  updated_at: "2026-08-21T10:00:00+08:00",
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("App", () => {
  it("挂载后加载并渲染待办列表", async () => {
    listTodos.mockResolvedValue([makeTodo(1, "买牛奶"), makeTodo(2, "写周报", true)]);
    render(<App />);

    // 等异步加载完成
    expect(await screen.findByText("买牛奶")).toBeInTheDocument();
    expect(screen.getByText("写周报")).toBeInTheDocument();
    expect(screen.getByText("1 项未完成")).toBeInTheDocument();
  });

  it("输入标题提交后调用创建接口并刷新", async () => {
    listTodos.mockResolvedValue([]);
    createTodo.mockResolvedValue(makeTodo(1, "新待办"));
    render(<App />);

    await screen.findByText("还没有待办, 添加一条或让 AI 帮你安排");

    const user = userEvent.setup();
    await user.type(screen.getByLabelText("待办标题"), "新待办");
    await user.click(screen.getByRole("button", { name: "添加" }));

    await waitFor(() => {
      expect(createTodo).toHaveBeenCalledWith("新待办");
      expect(listTodos).toHaveBeenCalledTimes(2); // 挂载 1 次 + 刷新 1 次
    });
  });

  it("加载失败时展示错误信息", async () => {
    listTodos.mockRejectedValue(new Error("无法连接服务器, 请确认后端已启动"));
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "无法连接服务器, 请确认后端已启动"
    );
  });

  it("勾选完成调用更新接口", async () => {
    listTodos.mockResolvedValue([makeTodo(1, "买牛奶")]);
    updateTodo.mockResolvedValue(makeTodo(1, "买牛奶", true));
    render(<App />);

    const user = userEvent.setup();
    await user.click(await screen.findByLabelText("完成 买牛奶"));

    await waitFor(() => {
      expect(updateTodo).toHaveBeenCalledWith(1, { completed: true });
    });
  });

  it("删除按钮调用删除接口", async () => {
    listTodos.mockResolvedValue([makeTodo(1, "旧待办")]);
    deleteTodo.mockResolvedValue(null);
    render(<App />);

    const user = userEvent.setup();
    await user.click(await screen.findByRole("button", { name: "删除" }));

    await waitFor(() => {
      expect(deleteTodo).toHaveBeenCalledWith(1);
    });
  });
});
