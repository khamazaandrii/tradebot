from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.config import Config
from app.keyboards import asset_keyboard, language_keyboard, main_menu
from app.locales import TEXTS, t
from app.storage import MemoryStorage

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(t("uk", "choose_language"), reply_markup=language_keyboard())


@router.message(Command("language"))
async def cmd_language(message: Message) -> None:
    await message.answer(t("uk", "choose_language"), reply_markup=language_keyboard())


@router.callback_query(F.data.startswith("lang:"))
async def set_language(callback: CallbackQuery, storage: MemoryStorage) -> None:
    lang = callback.data.split(":", 1)[1]
    if lang not in TEXTS:
        lang = "en"
    storage.set_lang(callback.from_user.id, lang)
    await callback.answer()
    await callback.message.answer(t(lang, "greeting"))
    await callback.message.answer(
        t(lang, "menu_title"), reply_markup=main_menu(lang)
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message, storage: MemoryStorage) -> None:
    lang = storage.get_lang(message.from_user.id)
    await message.answer(t(lang, "menu_title"), reply_markup=main_menu(lang))


@router.callback_query(F.data == "menu:main")
async def cb_menu_main(callback: CallbackQuery, storage: MemoryStorage) -> None:
    lang = storage.get_lang(callback.from_user.id)
    await callback.answer()
    await callback.message.edit_text(
        t(lang, "menu_title"), reply_markup=main_menu(lang)
    )


@router.callback_query(F.data.in_({"menu:crypto", "menu:stocks"}))
async def cb_menu_category(callback: CallbackQuery, storage: MemoryStorage) -> None:
    kind = callback.data.split(":", 1)[1]
    lang = storage.get_lang(callback.from_user.id)
    await callback.answer()
    await callback.message.edit_text(
        t(lang, "pick_asset"), reply_markup=asset_keyboard(kind, lang)
    )


@router.message(Command("help"))
async def cmd_help(message: Message, storage: MemoryStorage, config: Config) -> None:
    lang = storage.get_lang(message.from_user.id)
    await message.answer(t(lang, "help", limit=config.free_daily_limit))
