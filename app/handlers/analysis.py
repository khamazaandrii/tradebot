"""Running analyses: free-text questions and asset-button picks.

Every analysis runs as its own asyncio task: the user sees the text stream
into the message and can cancel it with the ⏹ button at any moment.
"""
import asyncio
import logging
import re
import secrets
import time

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.keyboards import stop_keyboard
from app.locales import t
from app.services.analyst import Analyst, RefusalError
from app.services.cache import AnalysisCache
from app.services.market_data import fetch_market_context
from app.storage import MemoryStorage

logger = logging.getLogger(__name__)
router = Router()

# Telegram caps a message at 4096 chars; leave room for the disclaimer.
MAX_ANSWER_LEN = 3800
MAX_TICKERS_PER_REQUEST = 2
# Telegram tolerates roughly one edit per second per chat.
EDIT_INTERVAL_SEC = 1.5
CURSOR = " ▌"

# A message that is just a ticker ("BTC", "$eth") — such analyses are the same
# for everyone, so they are shared through the TTL cache.
BARE_TICKER_RE = re.compile(r"^\s*\$?([A-Za-z]{2,6})\s*$")


def extract_tickers(text: str) -> list[str]:
    """Pick ticker candidates: uppercase latin tokens first (BTC, AAPL),
    otherwise any short latin word (btc, aapl)."""
    upper = re.findall(r"\b[A-Z]{2,6}\b", text)
    candidates = upper or [w.upper() for w in re.findall(r"\b[A-Za-z]{2,6}\b", text)]
    return list(dict.fromkeys(candidates))[:MAX_TICKERS_PER_REQUEST]


async def _safe_edit(bot: Bot, chat_id: int, message_id: int, text: str, markup) -> None:
    try:
        await bot.edit_message_text(
            text, chat_id=chat_id, message_id=message_id, reply_markup=markup
        )
    except TelegramRetryAfter as e:
        await asyncio.sleep(e.retry_after)
        try:
            await bot.edit_message_text(
                text, chat_id=chat_id, message_id=message_id, reply_markup=markup
            )
        except TelegramBadRequest:
            pass
    except TelegramBadRequest:
        # Usually "message is not modified" — safe to ignore.
        pass


async def begin_analysis(
    bot: Bot,
    chat_id: int,
    user_id: int,
    query_text: str,
    storage: MemoryStorage,
    config: Config,
    analyst: Analyst,
    cache: AnalysisCache,
    tasks: dict[str, asyncio.Task],
) -> None:
    """Entry point shared by text messages and asset buttons."""
    lang = storage.get_lang(user_id)

    bare = BARE_TICKER_RE.match(query_text)
    cache_ticker = bare.group(1).upper() if bare else None

    # A cache hit costs nothing, so it is served even over the daily limit
    # and is not charged against it.
    if cache_ticker:
        cached = cache.get(cache_ticker, lang)
        if cached:
            note = t(lang, "cached_note", ttl=config.cache_ttl_min)
            await bot.send_message(
                chat_id, f"{cached}\n\n{note}\n{t(lang, 'disclaimer')}"
            )
            return

    if storage.requests_today(user_id) >= config.free_daily_limit:
        await bot.send_message(
            chat_id, t(lang, "limit_reached", limit=config.free_daily_limit)
        )
        return
    storage.register_request(user_id)

    task_key = secrets.token_hex(8)
    name = cache_ticker or (extract_tickers(query_text) or ["…"])[0]
    placeholder = await bot.send_message(
        chat_id,
        t(lang, "thinking", name=name),
        reply_markup=stop_keyboard(task_key, lang),
    )

    task = asyncio.create_task(
        _run_analysis(
            bot=bot,
            chat_id=chat_id,
            message_id=placeholder.message_id,
            task_key=task_key,
            query_text=query_text,
            cache_ticker=cache_ticker,
            lang=lang,
            config=config,
            analyst=analyst,
            cache=cache,
        )
    )
    tasks[task_key] = task
    task.add_done_callback(lambda _: tasks.pop(task_key, None))


async def _run_analysis(
    bot: Bot,
    chat_id: int,
    message_id: int,
    task_key: str,
    query_text: str,
    cache_ticker: str | None,
    lang: str,
    config: Config,
    analyst: Analyst,
    cache: AnalysisCache,
) -> None:
    partial = ""
    try:
        contexts = []
        for ticker in extract_tickers(query_text):
            context = await fetch_market_context(ticker)
            if context:
                contexts.append(context)

        last_edit = 0.0
        async for delta in analyst.analyze_stream(
            query_text, "\n\n".join(contexts) or None, lang
        ):
            partial += delta
            now = time.monotonic()
            if now - last_edit >= EDIT_INTERVAL_SEC:
                last_edit = now
                await _safe_edit(
                    bot,
                    chat_id,
                    message_id,
                    partial[:MAX_ANSWER_LEN] + CURSOR,
                    stop_keyboard(task_key, lang),
                )

        answer = partial[:MAX_ANSWER_LEN]
        if cache_ticker and contexts:
            cache.set(cache_ticker, lang, answer)
        await _safe_edit(
            bot, chat_id, message_id, f"{answer}\n\n{t(lang, 'disclaimer')}", None
        )
    except asyncio.CancelledError:
        text = t(lang, "stopped")
        if partial:
            text = f"{partial[:MAX_ANSWER_LEN]}\n\n{text}"
        # Shield the final edit from the cancellation that got us here.
        await asyncio.shield(
            asyncio.create_task(_safe_edit(bot, chat_id, message_id, text, None))
        )
    except RefusalError:
        await _safe_edit(bot, chat_id, message_id, t(lang, "refusal"), None)
    except Exception:
        logger.exception("analysis failed (chat %s)", chat_id)
        await _safe_edit(bot, chat_id, message_id, t(lang, "error"), None)


@router.message(F.text, ~F.text.startswith("/"))
async def handle_question(
    message: Message,
    storage: MemoryStorage,
    config: Config,
    analyst: Analyst,
    cache: AnalysisCache,
    tasks: dict[str, asyncio.Task],
) -> None:
    await begin_analysis(
        bot=message.bot,
        chat_id=message.chat.id,
        user_id=message.from_user.id,
        query_text=message.text,
        storage=storage,
        config=config,
        analyst=analyst,
        cache=cache,
        tasks=tasks,
    )


@router.callback_query(F.data.startswith("analyze:"))
async def cb_analyze(
    callback: CallbackQuery,
    storage: MemoryStorage,
    config: Config,
    analyst: Analyst,
    cache: AnalysisCache,
    tasks: dict[str, asyncio.Task],
) -> None:
    ticker = callback.data.split(":", 1)[1]
    await callback.answer()
    await begin_analysis(
        bot=callback.bot,
        chat_id=callback.message.chat.id,
        user_id=callback.from_user.id,
        query_text=ticker,
        storage=storage,
        config=config,
        analyst=analyst,
        cache=cache,
        tasks=tasks,
    )


@router.callback_query(F.data.startswith("stop:"))
async def cb_stop(callback: CallbackQuery, tasks: dict[str, asyncio.Task]) -> None:
    task_key = callback.data.split(":", 1)[1]
    task = tasks.get(task_key)
    if task is not None and not task.done():
        task.cancel()
    await callback.answer("⏹")
