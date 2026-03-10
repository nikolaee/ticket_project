import asyncio
import logging
import os

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command

from database import TicketsDB
import hasher
import pandas as pd

from transliterate import translit


from dotenv import load_dotenv
load_dotenv('.env')
OWNER_IDS = os.getenv('owner_ids')
admin_router = Router()
db = TicketsDB()


class AdminStates(StatesGroup):
    waiting_payment_id = State()
    waiting_fio = State()
    waiting_promo_price = State()
    waiting_promo_uses = State()
    waiting_admin_id = State()
    deleting_admin = State()

@admin_router.message(Command('start'))
async def admin_panel(msg: Message):
    admin_list= await db.show_admins()
    admin_ids = [int(x.strip()) for x in admin_list.split()]
    if msg.from_user.id not in admin_ids and msg.from_user.id not in OWNER_IDS:
        await msg.answer("Нет доступа")
        return
    if msg.from_user.id in OWNER_IDS:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Проверить билет", callback_data="check_menu")],
            [InlineKeyboardButton(text="Создать промокод", callback_data="promo_menu")],
            [InlineKeyboardButton(text="Показать список промокодов", callback_data="promo_show")],
            [InlineKeyboardButton(text="Добавить администратора", callback_data="add_admin")],
            [InlineKeyboardButton(text="Показать всех администраторов", callback_data="show_admins")],
            [InlineKeyboardButton(text="Удалить администратора", callback_data="delete_admin")]
        ])
        text = "Панель владельца"
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Проверить билет", callback_data="check_menu")],
        ])
        text = "Панель администратора"
    await msg.answer(f"<b>{text}</b>", reply_markup=kb, parse_mode="HTML")


@admin_router.callback_query(F.data == "promo_show")
async def show_promo(callback:CallbackQuery):

    cols = ["Промокод", "Количество оставшихся использований", "Цена билета с промокодом", "Время создания (UTC+0)"]

    data = await db.show_promos()
    df = pd.DataFrame(data, columns=cols)
    df.to_csv('promocodes.csv', index=False, encoding="cp1251")
    kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Вернуться в меню", callback_data="owner_menu")]])
    await callback.message.answer_document(document=FSInputFile("promocodes.csv"))
    await callback.message.answer(text="CSV-файл с промокодами готов.", reply_markup=kb)
    os.remove('promocodes.csv')


@admin_router.callback_query(F.data == "add_admin")
async def add_admin_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Введите user id админа. Используйте <code>@userinfobot</code> для его получения.", parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_admin_id)
    await callback.answer()


@admin_router.message(AdminStates.waiting_admin_id)
async def add_admin(msg: Message, state: FSMContext):
    admin_id = msg.text.strip()
    try:
        logging.info(f'Добавляю админа {admin_id}')
        await db.add_admin(admin_id)
        logging.info(f'Добавлен новый админ {admin_id}')
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Вернуться в меню", callback_data="owner_menu")],
             [InlineKeyboardButton(text="Показать все user id админов", callback_data="show_admins")]])
        await msg.answer(
            "<b>Админ добавлен. Не забудь проверить его с помощью таблички по кнопке снизу </b>",
            parse_mode="HTML",
            reply_markup=kb
        )
    except TypeError as e:
        await msg.answer("ID должен быть числом")
    await state.clear()


@admin_router.callback_query(F.data == "show_admins")
async def show_admins(callback: CallbackQuery):
    admin_ids = await db.show_admins()
    admin_ids_list = list(admin_ids.split())
    kb =InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Вернуться в меню", callback_data="owner_menu")]])
    await callback.message.edit_text("ID администраторов:\n"+"\n".join(f"<code>{ass}</code>" for ass in admin_ids_list), parse_mode="HTML", reply_markup=kb)


@admin_router.callback_query(F.data == "delete_admin")
async def start_delete_admin(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Введите user id админа. Используйте <code>@userinfobot</code> для его получения.", parse_mode="HTML"
    )
    await state.set_state(AdminStates.deleting_admin)
    await callback.answer()

@admin_router.message(AdminStates.deleting_admin)
async def delete_admin(msg:Message, state:FSMContext):
    admin_id = msg.text.strip()
    logging.info(f'Удаляю админа {admin_id}')
    await db.delete_admin(admin_id)
    logging.info(f'Удален админ {admin_id}')
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Вернуться в меню", callback_data="owner_menu")],
        [InlineKeyboardButton(text="Показать все user id админов", callback_data="show_admins")]])
    await msg.answer(
        "<b>Админ удален. Не забудь проверит с помощью таблички по кнопке снизу </b>",
        parse_mode="HTML",
        reply_markup=kb
    )
    await state.clear()

@admin_router.callback_query(F.data == "check_menu")
async def start_check(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        " <b>Проверка билета</b>\n\n",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_payment_id)
    await callback.answer()


@admin_router.callback_query(F.data == "owner_menu")
async def start_check(callback: CallbackQuery, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Проверить билет", callback_data="check_menu")],
        [InlineKeyboardButton(text="Создать промокод", callback_data="promo_menu")],
        [InlineKeyboardButton(text="Показать список промокодов", callback_data="promo_show")],
        [InlineKeyboardButton(text="Добавить администратора", callback_data="add_admin")],
        [InlineKeyboardButton(text="Показать всех администраторов", callback_data="show_admins")],
        [InlineKeyboardButton(text="Удалить администратора", callback_data="delete_admin")]
    ])
    await callback.message.edit_text(
        " <b>Меню владельца</b>\n\n",
        parse_mode="HTML", reply_markup=kb
    )
    await callback.answer()


@admin_router.message(AdminStates.waiting_payment_id)
async def process_check(msg: Message, state: FSMContext):
    text = msg.text.strip()

    if "|" in text:
        try:
            payment_id, fio = text.split("|", 1)
            fio = fio.strip()
            ru_fio = translit(fio, 'ru', reversed=False)
            hashed_fio = hasher.hash_name(ru_fio, payment_id)
            logging.info(f"Проверяю билет для {payment_id}, {ru_fio}")
            ticket = await db.get_user_info(payment_id, hashed_fio)
            if ticket:
                status = "✅ Билет действителен" if ticket.get('status') == 'buyed' else "❌ Уже активирован"
                kb = InlineKeyboardMarkup(inline_keyboard=[

                    [InlineKeyboardButton(text="🔙 Меню", callback_data="check_menu")]
                ])
                await msg.answer(
                    f"{status}\n<code>{payment_id}</code>\nФИО: {translit(fio, 'ru', reversed=False)}",
                    reply_markup=kb, parse_mode="HTML"
                )
                await db.update_ticket(payment_id)
            else:
                kb = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Меню", callback_data="admin_menu")]
                ])
                await msg.answer(f"❌ Билет <code>{payment_id}</code> не найден", reply_markup=kb, parse_mode="HTML")
        except ValueError:
            await msg.answer("❌ Формат: <code>PAY123|Иванов Иван</code>", parse_mode="HTML")
        await state.clear()
        return

    await state.clear()


@admin_router.callback_query(F.data == "promo_menu")
async def create_promo_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(" <b>Цена билета при использовании (руб):</b>\nНапример: 400", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_promo_price)
    await callback.answer()


@admin_router.message(AdminStates.waiting_promo_price)
async def promo_price(msg: Message, state: FSMContext):
    price = msg.text.strip()
    await state.update_data(price=price)
    await state.set_state(AdminStates.waiting_promo_uses)
    await msg.answer(" <b>Макс. использований:</b>\nНапример: 100", parse_mode="HTML")


@admin_router.message(AdminStates.waiting_promo_uses)
async def promo_uses(msg: Message, state: FSMContext):
    data = await state.get_data()
    uses = int(msg.text.strip())

    import uuid
    promo_code = f"{uuid.uuid4().hex[:6].upper()}"
    price = data['price']
    await db.add_promo(promo_code, uses, price)

    link = f"https://t.me/vticketsrbot?start={promo_code}"

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=" Назад", callback_data="owner_menu")]
    ])

    await msg.answer(
        f" <b>Промокод создан!</b>\n\n"
        f"<code>{promo_code}</code>\n"
        f"{data['price']}₽\n"
        f"Доступно: {uses}\n\n"
        f"<code>{link}</code>",
        reply_markup=kb, parse_mode="HTML"
    )
    await state.clear()
