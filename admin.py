import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command
from config import ADMIN_IDS, OWNER_IDS, PROMO_CODES
from database import TicketsDB
import hasher
from transliterate import translit
admin_router = Router()
db = TicketsDB()

class AdminStates(StatesGroup):
    waiting_payment_id = State()
    waiting_fio = State()
    waiting_promo_price = State()
    waiting_promo_uses = State()


@admin_router.message(Command('start'))
async def admin_panel(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        await msg.answer("Нет доступа")
        return
    if msg.from_user.id in OWNER_IDS:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎫 Проверить билет", callback_data="check_menu")],
            [InlineKeyboardButton(text="🎫 Создать промокод", callback_data="promo_menu")],
        ])
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎫 Проверить билет", callback_data="check_menu")],
        ])
    await msg.answer("👮‍♂️ <b>Админ-панель</b>", reply_markup=kb, parse_mode="HTML")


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
        [InlineKeyboardButton(text="🎫 Проверить билет", callback_data="check_menu")],
        [InlineKeyboardButton(text="🎫 Создать промокод", callback_data="promo_menu")],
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
                    [InlineKeyboardButton(text="✅ Активировать", callback_data=f"activate_{payment_id}")],
                    [InlineKeyboardButton(text="🔙 Меню", callback_data="admin_menu")]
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
                await msg.answer(f"❌ Билет <code>{payment_id}</code> не найден",reply_markup=kb, parse_mode="HTML")
        except ValueError:
            await msg.answer("❌ Формат: <code>PAY123|Иванов Иван</code>", parse_mode="HTML")
        await state.clear()
        return

    await state.update_data(payment_id=text)
    await msg.answer("👤 Введите ФИО из паспорта:")
    await AdminStates.waiting_fio.set()

@admin_router.callback_query(F.data == "promo_menu")
async def create_promo_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("💰 <b>Цена промокода (руб):</b>\nНапример: 0.50", parse_mode="HTML")
    await state.set_state(AdminStates.waiting_promo_price)
    await callback.answer()


@admin_router.message(AdminStates.waiting_promo_price)
async def promo_price(msg: Message, state: FSMContext):
    price = msg.text.strip()
    await state.update_data(price=price)
    await state.set_state(AdminStates.waiting_promo_uses)
    await msg.answer("🔢 <b>Макс. использований:</b>\nНапример: 5")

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
        [InlineKeyboardButton(text="🔙 Назад", callback_data="owner_menu")]
    ])

    await msg.answer(
        f"🎉 <b>Промокод создан!</b>\n\n"
        f"🆔 <code>{promo_code}</code>\n"
        f"💰 {data['price']}₽\n"
        f"🔢 Доступно: {uses}\n\n"
        f"🔗 <code>{link}</code>",
        reply_markup=kb, parse_mode="HTML"
    )
    await state.clear()