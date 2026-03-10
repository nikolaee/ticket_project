import asyncio

import aiosqlite
import sqlite3

class TicketsDB:
    def __init__(self, db_path = '/data/tickets.db'):
        self.db_path = db_path


    async def initialization(self):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute('''
            CREATE TABLE IF NOT EXISTS tickets
            (
             id INTEGER PRIMARY KEY AUTOINCREMENT,
                payment_id TEXT UNIQUE,
                fio_hashed TEXT,
                status TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')
            await conn.execute('''
                        CREATE TABLE IF NOT EXISTS promos
                        (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                            promo TEXT,
                            usages INTEGER,
                            value INTEGER,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                        ''')
            await conn.execute('''
                        CREATE TABLE IF NOT EXISTS admins
                        (
                            admin_id INTEGER UNIQUE,
                            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                        )
                        ''')
            await conn.commit()
    async def add_ticket(self, payment_id, fio_hashed, status):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                "INSERT INTO tickets (payment_id, fio_hashed, status) VALUES (?, ?, ?)",
                (payment_id, fio_hashed, status)
            )
            await conn.commit()
    async def update_ticket(self, payment_id):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                "UPDATE tickets SET status = 'used' WHERE payment_id = ? AND status != 'used'",
                (payment_id,)
            )
            await conn.commit()

    async def get_user_ticket(self, user_id: int):
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                "SELECT * FROM tickets WHERE user_id = ? AND status != 'used' ORDER BY id DESC LIMIT 1",
                (user_id,)
            )
            row = await cursor.fetchone()
            return dict(row) if row else None
    async def get_user_info(self, payment_id, fio_hashed):
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = await conn.execute(
                "SELECT * FROM tickets WHERE payment_id = ? AND fio_hashed = ?",
                (payment_id, fio_hashed, )
            )
            row = await cursor.fetchone()
            return dict(row) if row else None



    async def add_promo(self, promo, usages, value):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                '''
                INSERT INTO promos (promo, usages, value) VALUES (?, ?, ?)
                ''', (promo, usages, value)
            )
            await conn.commit()

    async def update_promo_usage(self, promo):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                    '''
                    UPDATE promos
                    SET usages = usages - 1
                    WHERE promo = ? AND usages > 0
                    ''', (promo,))
            await conn.commit()

    async def get_promo(self, promo):
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                "SELECT promo, value, usages FROM promos WHERE promo = ?",
                (promo,)
            )
            row = await cursor.fetchone()
            if row is None:

                return None

            return {
                'promo': row[0],
                'value': row[1],
                'usages': row[2],
            }
    async def add_admin(self, admin_id: int):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                '''
                INSERT INTO admins
                (admin_id) VALUES (?)
                ''', (admin_id,)
            )
            await conn.commit()
    async def delete_admin(self, admin_id: int):
        async with aiosqlite.connect(self.db_path) as conn:
            await conn.execute(
                '''
                DELETE FROM admins
                WHERE admin_id = ?
                ''', (admin_id,)
            )
            await conn.commit()
    async def show_admins(self) -> str:
        async with aiosqlite.connect(self.db_path) as conn:
            cursor = await conn.execute(
                '''
                SELECT * FROM admins
                '''
            )
            rows = await cursor.fetchall()

            if not rows:
                return "Администраторы не добавлены"

            admin_list = " ".join([str(row[0]) for row in rows])
            return admin_list

    async def show_promos(self):
        async with aiosqlite.connect(self.db_path) as conn:
            promos = []
            cursor = await conn.execute(
                '''
                SELECT promo, usages, value, created_at FROM promos
                ORDER BY created_at DESC
                '''
            )
            rows = await cursor.fetchall()
            promos = [[promo, usages, value, created_at] for promo, usages, value, created_at in rows]
            return promos

