from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "潮汐 TIDE · 短视频热点选题推荐系统"
    database_url: str = "mysql+pymysql://tide:tide@127.0.0.1:3307/tide?charset=utf8mb4"
    redis_url: str = "redis://localhost:6379/0"
    redis_cache_enabled: bool = True
    redis_cache_ttl_seconds: int = 30

    collect_interval_minutes: int = 30
    scheduler_enabled: bool = True
    platform_enabled: str = "weibo,bilibili"

    supply_refresh_enabled: bool = True
    supply_refresh_interval_minutes: int = 60
    supply_refresh_limit: int = 5
    supply_refresh_pages: int = 1

    embedding_enabled: bool = True
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    embedding_match_threshold: float = 0.78
    embedding_device: str = "cpu"
    hf_endpoint: str = ""

    llm_api_key: str = ""
    llm_base_url: str = "https://open.bigmodel.cn/api/paas/v4"
    llm_model: str = "glm-4.7-flash"

    @property
    def enabled_platforms(self) -> list[str]:
        return [p.strip() for p in self.platform_enabled.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
