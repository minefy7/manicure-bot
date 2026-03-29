"""Точка входа Telegram-бота."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

import database
from config import Config, load_config
from handlers.admin import router as admin_router
from handlers.user import router as user_router


def setup_dispatcher(config: Config) -> Dispatcher:
    """Создает диспетчер и подключает роутеры."""
    dp = Dispatcher()
    dp["config"] = config
    dp.include_router(admin_router)
    dp.include_router(user_router)
    return dp


async def main() -> None:
    """Инициализирует бота и запускает polling."""
    logging.basicConfig(level=logging.INFO)
    config = load_config()

    if not config.bot_token:
        raise RuntimeError("Укажите BOT_TOKEN в .env, переменных окружения или config.py.")

    database.init_db()
    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = setup_dispatcher(config)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
