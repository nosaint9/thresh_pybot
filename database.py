from datetime import date
from pathlib import Path
import aiosqlite
from dateutil.relativedelta import relativedelta
from config import config

DB_NAME = Path(__file__).resolve().parent / "database.db"


async def init_db() -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                pro BOOL DEFAULT FALSE,
                pro_date DATETIME
            );
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS admins (
                user_id BIGINT PRIMARY KEY
            );
        """)
        await db.execute(
            "INSERT OR IGNORE INTO admins (user_id) VALUES (?)",
            (config.owner_id,)
        )
        await db.commit()


async def drop_users() -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DROP TABLE IF EXISTS users;")
        await db.commit()


async def new_user(user_id: int) -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, pro) VALUES (?, ?)",
            (user_id, False)
        )
        await db.commit()


async def activate_pro(to_months: int, user_id: int) -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        today = date.today()
        out_date = today + relativedelta(months=to_months)
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, pro) VALUES (?, ?)",
            (user_id, False)
        )
        await db.execute(
            "UPDATE users SET pro=TRUE, pro_date=? WHERE user_id=?",
            (out_date.isoformat(), user_id)
        )
        await db.commit()


async def revoke_pro(user_id: int) -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET pro=FALSE, pro_date=NULL WHERE user_id=?",
            (user_id,)
        )
        await db.commit()


async def check_pro(user_id: int) -> bool:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT pro, pro_date FROM users WHERE user_id = ? LIMIT 1",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()

        if row is None:
            return False

        is_pro = bool(row[0])
        pro_date_str = row[1]

        if is_pro and pro_date_str:
            pro_end_date = date.fromisoformat(pro_date_str)

            if date.today() > pro_end_date:
                await db.execute(
                    "UPDATE users SET pro = FALSE, pro_date = NULL WHERE user_id = ?",
                    (user_id,),
                )
                await db.commit()
                return False

        return is_pro


async def is_admin(user_id: int) -> bool:
    if user_id == config.owner_id:
        return True
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT 1 FROM admins WHERE user_id = ? LIMIT 1",
            (user_id,)
        ) as cursor:
            return await cursor.fetchone() is not None


async def add_admin(user_id: int) -> None:
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR IGNORE INTO admins (user_id) VALUES (?)",
            (user_id,)
        )
        await db.commit()


async def remove_admin(user_id: int) -> bool:
    if user_id == config.owner_id:
        return False
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "DELETE FROM admins WHERE user_id = ?",
            (user_id,)
        )
        await db.commit()
    return True


async def get_stats() -> tuple[int, int, int]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT COUNT(*) FROM users") as c1:
            total_users = (await c1.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM users WHERE pro = TRUE") as c2:
            pro_users = (await c2.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM admins") as c3:
            total_admins = (await c3.fetchone())[0]
    return total_users, pro_users, total_admins


async def get_all_users() -> list[int]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            rows = await cursor.fetchall()
            return [row[0] for row in rows]
