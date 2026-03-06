import pytz
import datetime
from datetime import date
MSK = pytz.timezone('Europe/Moscow')


def msk_today():
    return datetime.datetime.now(MSK).date()

print(msk_today().day == 8 and msk_today().month == 3)