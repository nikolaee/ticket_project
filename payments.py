import yookassa
from yookassa import Payment, Configuration
import uuid

import os
from dotenv import load_dotenv
load_dotenv('.env')

Configuration.account_id = os.getenv('account_id')
Configuration.secret_key = os.getenv('secret_key')

def create(amount, chat_id):
    id_key = str(uuid.uuid4())
    payment = Payment.create({
        "amount": {
            "value": amount,
            "currency": "RUB"
        },
        "confirmation": {
            "type": "redirect",
            "return_url": "https://t.me/vticketsrbot"
        },
        "capture": True,
        'metadata': {
            'chat_id': chat_id
        },
        "description": "Покупка билетов на Rock фестиваль 'ON DOWN | NA DNE'"
    }, id_key)
    return payment.confirmation.confirmation_url, payment.id
def check(payment_id):
    payment = yookassa.Payment.find_one(payment_id)
    if payment.status == 'succeeded':
        return payment.metadata
    else:
        return False