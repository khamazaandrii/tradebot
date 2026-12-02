"""Application configuration loaded from environment / .env."""
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    anthropic_api_key: str
    model: str
    free_daily_limit: int
    cache_ttl_min: int


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN")
    anthropic_api_key = os.getenv("ANTHROPIC_API_KEY")
    if not bot_token or not anthropic_api_key:
        raise RuntimeError(
            "BOT_TOKEN and ANTHROPIC_API_KEY must be set (see .env.example)"
        )
    return Config(
        bot_token=bot_token,
        anthropic_api_key=anthropic_api_key,
        model=os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5"),
        free_daily_limit=int(os.getenv("FREE_DAILY_LIMIT", "3")),
        cache_ttl_min=int(os.getenv("ANALYSIS_CACHE_TTL_MIN", "15")),
    )
