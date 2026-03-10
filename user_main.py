import asyncio
import logging
from aiogram import Bot, Dispatcher, Router
from aiogram.fsm.storage.memory import MemoryStorage

import os
from database import TicketsDB
from user import user_router
from admin import admin_router

from dotenv import load_dotenv
load_dotenv('.env')
TOKEN_USER = os.getenv('TOKEN_USER')
TOKEN_ADMIN = os.getenv('TOKEN_ADMIN')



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

    await db.initialization()


    await asyncio.gather(
        start_user_bot(),
        start_admin_bot(),
        return_exceptions=True
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
