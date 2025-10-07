
import sys
import psycopg
from psycopg import sql

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

import asyncio

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())



BOT_TOKEN = 'Сюда токен бота вставить'
PG_HOST = "127.0.0.1"
PG_PORT = 5432
PG_USER = "postgres"
PG_PASSWORD = "***"
PG_ADMIN_DB = "postgres"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

async def create_database(dbname: str, owner: str | None = None, encoding: str | None = None) -> str:

        sql = f"CREATE DATABASE {dbname}"
        opts = []
        if owner:
            opts.append(f'OWNER "{owner}"')
        if encoding:
            opts.append(f"ENCODING '{encoding}'")
        if opts:
            sql += " WITH " + " ".join(opts)

        conn = await psycopg.AsyncConnection.connect(
            host=PG_HOST,
            port=PG_PORT,
            user=PG_USER,
            password=PG_PASSWORD,
            dbname=PG_ADMIN_DB,
        )

        await conn.set_autocommit(True)
        async with conn.cursor() as cur:
            await cur.execute(sql)

        # создание БД
        await create_tables(dbname)
        await conn.close()

        return f"База данных {dbname} успешно создана и в ней таблицы clients и phonenumbers"

async def create_tables(dbname: str) -> None:
    # Создаем таблицы clients и phonenumbers в базе dbname
    conn = await psycopg.AsyncConnection.connect(
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USER,
        password=PG_PASSWORD,
        dbname=dbname,
    )

    await conn.set_autocommit(True)
    async with conn.cursor() as cur:
        await cur.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id SERIAL PRIMARY KEY,
                    first_name TEXT NOT NULL,
                    phone TEXT NOT NULL
                );
        """)
        await cur.execute("""
                CREATE TABLE IF NOT EXISTS phonenumbers (
                    id SERIAL PRIMARY KEY,
                    client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
                    phone TEXT
                );
        """)

        await conn.close()
# добавляем нового клиента в таблицу clients и телефон в phonenumbers
async def insert_client(dbname, first_name, phone=None):
    conn = await psycopg.AsyncConnection.connect(
        host=PG_HOST,
        port=PG_PORT,
        user=PG_USER,
        password=PG_PASSWORD,
        dbname=dbname,
    )

    await conn.set_autocommit(True)
    async with conn.cursor() as cur:
        await cur.execute("""
            INSERT INTO clients(first_name, phone)
            VALUES (%s, %s) RETURNING id
            """, (first_name, phone)
                          )
        row = await cur.fetchone()
        client_id = row[0] if row else None
        if phone is None:
            await cur.execute(
                "INSERT INTO phonenumbers (client_id, phone) VALUES (%s, %s)",
                (client_id, phone))

        return client_id

@dp.message(Command(commands=["addclient"]))
async def cmd_addclient(message: Message):
    text = message.text or ""
    tokens = text.split()
    if len(tokens) < 3:
        await message.reply("Укажите параметры: /addclient dbname first_name phone")

    dbname = tokens[1]
    first_name = tokens[2]
    phone = tokens[3] if len(tokens) > 3 else None

    client_id = await insert_client(dbname, first_name, phone)
    await message.reply(f"Клиент добавлен: {client_id}")



@dp.message(Command(commands="start"))
async def cmd_help(message: Message):
    await message.reply(
        "Команда /createdb <имя> — создать базу данных на PostgreSQL.\n"
        "Укажите параметры: /addclient dbname first_name phone\n"
        ""
    )

@dp.message(Command(commands=["createdb"]))
async def cmd_createdb(message: Message):
    args_text = message.text.partition(" ")[2].strip()
    if not args_text:
        await message.reply("Укажите имя базы. Пример: /createdb test_db1")
        return
    parts = args_text.split()
    dbname = parts[0]
    owner = None
    encoding = None
    for p in parts[1:]:
        if '=' in p:
            k, v = p.split('=', 1)
            if k.lower() == 'owner':
                owner = v
            elif k.lower() == 'encoding':
                encoding = v

    result_msg = await create_database(dbname, owner, encoding)
    await message.reply(result_msg)


async def main():
    try:
        print("Starting bot...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
        asyncio.run(main())