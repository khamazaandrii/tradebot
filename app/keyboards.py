from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.locales import t

CRYPTO_ASSETS = ["BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "TON", "ADA"]
STOCK_ASSETS = ["AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "GOOGL", "META", "NFLX"]

ASSETS_PER_ROW = 4


def language_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇺🇦 Українська", callback_data="lang:uk"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
            ]
        ]
    )


def main_menu(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "crypto_btn"), callback_data="menu:crypto"
                ),
                InlineKeyboardButton(
                    text=t(lang, "stocks_btn"), callback_data="menu:stocks"
                ),
            ]
        ]
    )


def asset_keyboard(kind: str, lang: str) -> InlineKeyboardMarkup:
    assets = CRYPTO_ASSETS if kind == "crypto" else STOCK_ASSETS
    rows = [
        [
            InlineKeyboardButton(text=asset, callback_data=f"analyze:{asset}")
            for asset in assets[i : i + ASSETS_PER_ROW]
        ]
        for i in range(0, len(assets), ASSETS_PER_ROW)
    ]
    rows.append(
        [InlineKeyboardButton(text=t(lang, "back"), callback_data="menu:main")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def stop_keyboard(task_key: str, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "stop_btn"), callback_data=f"stop:{task_key}"
                )
            ]
        ]
    )
