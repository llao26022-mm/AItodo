"""应用配置模块。

通过 pydantic-settings 从环境变量 / .env 文件读取全部配置,
禁止在代码中硬编码数据库连接、API Key 等敏感信息。
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全局配置项。

    属性说明:
        database_url: SQLAlchemy 连接串, 例: postgresql+psycopg2://user:pass@localhost:5432/aitodo
        cors_origins: 允许跨域的前端地址, 逗号分隔
        ai_api_key:   LLM 服务商 API Key, 仅在后端使用, 绝不下发给前端
        ai_base_url:  LLM 服务商 OpenAI 兼容接口地址
        ai_model:     使用的模型名
        ai_max_turns: AI 工具调用循环最大轮数, 防止死循环
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        # 环境变量优先级高于 .env 文件, 便于容器/CI 覆盖
        extra="ignore",
    )

    # ---- 数据库 ----
    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/aitodo"

    # ---- 跨域 ----
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ---- AI(第二阶段) ----
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_max_turns: int = 8

    @property
    def cors_origin_list(self) -> list[str]:
        """把逗号分隔的 cors_origins 拆成列表, 供 CORSMiddleware 使用。"""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_enabled(self) -> bool:
        """AI 功能是否已配置(有 Key 才可用)。"""
        return bool(self.ai_api_key)


@lru_cache
def get_settings() -> Settings:
    """返回单例 Settings, lru_cache 避免每次请求重复解析环境变量。"""
    return Settings()
