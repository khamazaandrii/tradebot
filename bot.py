import asyncio
import logging

from aiogram import Bot, Dispatcher

from app.config import load_config
from app.handlers import analysis, start
from app.services.analyst import Analyst
from app.services.cache import AnalysisCache
from app.storage import MemoryStorage


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    config = load_config()

    bot = Bot(config.bot_token)
    dp = Dispatcher()
    # Shared dependencies, injected into handlers by argument name.
    dp["config"] = config
    dp["storage"] = MemoryStorage()
    dp["analyst"] = Analyst(config.anthropic_api_key, config.model)
    dp["cache"] = AnalysisCache(config.cache_ttl_min * 60)
    dp["tasks"] = {}  # running analysis tasks, keyed for the ⏹ stop button

    dp.include_router(start.router)
    dp.include_router(analysis.router)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
