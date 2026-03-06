import asyncio
import logging
from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage

from database import TicketsDB
from user import user_router
from admin import admin_router
from config import TOKEN_USER, TOKEN_ADMIN


db = TicketsDB()


async def start_user_bot():

    logging.info("Запуск")
    bot = Bot(token=TOKEN_USER)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(user_router)

    await dp.start_polling(bot)


async def start_admin_bot():

    logging.info("Запуск admin")
    bot = Bot(token=TOKEN_ADMIN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(admin_router)

    await dp.start_polling(bot)


async def main():
    logging.info("gathering")

    # Инициализация БД (общая для обоих ботов)
    await db.initialization()

    # Параллельный запуск ботов
    await asyncio.gather(
        start_user_bot(),  # 👥 User Bot
        start_admin_bot(),  # 👮 Admin Bot
        return_exceptions=True
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
