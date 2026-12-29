"""Runtime settings, read from environment variables (12-factor)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SUPGRAPH_", extra="ignore")

    database_url: str | None = None      # None: in-memory store (tests, local demo)
    model_provider: str = "offline"      # "offline" (rules) or "bedrock" (answer wording only)
    graph_provider: str = "local"        # "local" (store-backed graph) or "neptune" (Neptune Analytics)
    neptune_graph_id: str = ""
    kb_id: str = ""                      # Bedrock Knowledge Base id for supplier reports
    aws_region: str = "us-east-1"
    max_depth: int = 3                   # dependency path length bound
    bedrock_model_id: str = "anthropic.claude-3-5-haiku-20241022-v1:0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
