import os
from aiogram import Bot, Dispatcher, Router, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandStart

from payments import create, check
from generate_qr import create_qr
import hasher
from database import TicketsDB

import logging
from aiogram.types import (Message, CallbackQuery, InlineKeyboardMarkup,
                           InlineKeyboardButton, FSInputFile)
from aiogram.utils.keyboard import InlineKeyboardBuilder

user_router = Router()
db = TicketsDB()

from dotenv import load_dotenv
load_dotenv('.env')
PRICE = os.getenv("PRICE")

class BuyerForm(StatesGroup):
    waiting_fio = State()
    waiting_promo = State()

@user_router.message(CommandStart())
async def start_handler(msg: Message, state:FSMContext):

    args = msg.text.split()
    promo = args[1] if len(args) > 1 else None
    logging.info(promo)
    await state.update_data(promo=promo)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Купить билет", callback_data="buy_ticket")],
        [InlineKeyboardButton(text="Ввести промокод", callback_data="enter_promo")]
    ])
    await msg.answer(
        text="Приветствуем! Это бот для покупки билетов на Rock фестиваль \n'ON DOWN | NA DNE'\n Подробнее о мероприятии: https://t.me/ondownfest/3  \n Стоимость билета - 600 рублей",
        reply_markup=kb, parse_mode="HTML")

@user_router.callback_query(F.data == "enter_promo")
async def enter_promo_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "Введите промокод:", parse_mode="HTML"
    )
    await state.set_state(BuyerForm.waiting_promo)
    await callback.answer()

@user_router.message(BuyerForm.waiting_promo)
async def use_promo(msg:Message, state:FSMContext):
    promo = msg.text.strip()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Вернуться в меню",
                              callback_data="buy_again")],
        [InlineKeyboardButton(text="Ввести промокод ещё раз",
                              callback_data="enter_promo")]])
    try:
        promo_info = await db.get_promo(promo)
        if promo_info["usages"]>0:
            await state.update_data(promo=promo)
            await msg.answer(f"Промокод {promo} применён! \nСтоимость билета с промо:\n{promo_info['value']}руб.", reply_markup=kb)
        else:
            await msg.answer(
                f"Закончились использования промокода.  \nПроверьте правильность написания или используйте другой",
                reply_markup=kb)
    except Exception as e:
        await msg.answer(f"Промокод не применён из-за ошибки: {e}. \nПроверьте правильность написания или используйте другой", reply_markup=kb)

@user_router.callback_query(F.data == "buy_ticket")
async def buy_ticket(callback: CallbackQuery, state:FSMContext):
    promo = await state.get_value("promo")
    data = callback.data.split('_')
    final_price = PRICE
    logging.info(data)
    if promo:
        promo_info = await db.get_promo(promo)
        try:

            pricePromo = promo_info['value']
            usagesLeft = promo_info['usages']
            if usagesLeft >0:
                final_price = pricePromo
                logging.info(f"✅ Промокод {promo}: {final_price}₽")
                await callback.answer(f"Применён промокод {promo}: цена с ним составляет {final_price} руб.")
            else:
                await callback.answer(f"Количество использований промокода закончилось")
        except Exception as e:
            logging.warning(f"Error getting promo info: {e}")
            await callback.answer("❌ Ошибка промокода")

    payment_url, payment_id = create(final_price, callback.from_user.id)
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text=f"Оплатить {final_price}руб.", callback_data='payment', url=payment_url))
    builder.add(InlineKeyboardButton(text="Проверить покупку", callback_data=f'check_{payment_id}'))
    await callback.message.edit_text(
        f"Ссылка на оплату билета: {payment_url} \n ID платежа: {payment_id} \n После оплаты, нажмите кнопку 'Проверить покупку билета'",
        reply_markup=builder.as_markup())
    await callback.answer()


@user_router.callback_query(lambda c: 'check' in c.data)
async def check_handler(callback: CallbackQuery, state: FSMContext):
    payment_id = callback.data.split("_")[1]
    promo = await state.get_value("promo")
    result = check(payment_id)

    builder = InlineKeyboardBuilder()
    if result:
        await state.update_data(payment_id=payment_id)
        builder.add(InlineKeyboardButton(text='Согласен', callback_data='enter_initials'))
        await callback.message.answer('Всё успешно! Теперь просим вас оставить ФИО. Нажимая на кнопку "согласен", вы даёте согласие на обработку ФИО, USER ID в Telegram и данных платежа для покупки билета на "ON DOWN | NA DNE" согласно ФЗ-152.', reply_markup=builder.as_markup())
        await db.update_promo_usage(promo)

    else:
        await callback.message.answer('Оплата не прошла, попробуйте ещё раз', reply_markup=builder.as_markup())
    await callback.answer()


@user_router.callback_query(F.data == 'enter_initials')
async def enter_fio_handler(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BuyerForm.waiting_fio.state)

    data = await state.get_data()
    await state.set_data(data)
    await callback.message.edit_text(
        "👤 <b>Заполните ФИО</b>\n\n"
        "Введите полное ФИО (Фамилия Имя Отчество):\n"
        "<i>Пример: Иванов Иван Иванович</i>",
        parse_mode="HTML"
    )
    await callback.answer()


@user_router.message(BuyerForm.waiting_fio)
async def process_fio(msg: Message, state: FSMContext):
    fio = msg.text.strip()

    if len(fio.split()) < 2:
        await msg.answer(" Введите полное ФИО (минимум Фамилия Имя)")
        return
    elif len(fio.split()) > 3:
        await msg.answer(" Введите только ФИО (Фамилия Имя Отчество)")
        return

    data = await state.get_data()
    payment_id = data.get('payment_id')
    hashed_fio = hasher.hash_name(fio, payment_id=payment_id)
    create_qr(payment_id, fio)
    qr_code_for_user = FSInputFile(f'qr_{payment_id}.png')
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Вернуться к покупке", callback_data="buy_again")],
    ])
    await msg.answer_photo(photo=qr_code_for_user,
                           caption=f" <b>Спасибо за покупку!</b>\n\n"
                                   f"Ваш билет сгенерирован. Предъявите его на входе.\n",
                           reply_markup=kb,
                           parse_mode="HTML")

    if os.path.exists(f"qr_{payment_id}.png"):
        try:
            os.remove(f"qr_{payment_id}.png")
            logging.info("QR успешно удалён")
        except Exception as e:
            logging.info(f"QR не удалён. Ошибка {e}")
    else:
        logging.info(f"Не удалось найти файл по пути qr_{payment_id}.png")
    await db.add_ticket(payment_id, hashed_fio, status="buyed")
    await state.clear()


@user_router.callback_query(F.data == "buy_again")
async def buy_again(callback: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Купить билет", callback_data="buy_ticket")],
        [InlineKeyboardButton(text="Ввести промокод", callback_data="enter_promo")]
    ])
    await callback.message.answer(
        "Приветствуем! Это бот для покупки билетов на Rock фестиваль\n"
        "'ON DOWN | NA DNE'\n"
        "Подробнее о мероприятии: [https://t.me/ondownfest/3](https://t.me/ondownfest/3)\n"
        "Стоимость билета - 600 рублей",
        reply_markup=kb,
        parse_mode="HTML"
    )
    await callback.answer()
