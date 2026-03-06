import logging

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import Command
from config import ADMIN_IDS
from database import TicketsDB
import hasher
from transliterate import translit
admin_router = Router()
db = TicketsDB()

class AdminStates(StatesGroup):
    waiting_payment_id = State()
    waiting_fio = State()



@admin_router.message(Command('start'))
async def admin_panel(msg: Message):
    if msg.from_user.id not in ADMIN_IDS:
        await msg.answer("Нет доступа")
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎫 Проверить билет", callback_data="admin_menu")],

    ])
    await msg.answer("👮‍♂️ <b>Админ-панель</b>", reply_markup=kb, parse_mode="HTML")


@admin_router.callback_query(F.data == "admin_menu")
async def start_check(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        " <b>Проверка билета</b>\n\n",
        parse_mode="HTML"
    )
    await state.set_state(AdminStates.waiting_payment_id)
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


