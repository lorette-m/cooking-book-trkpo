import argparse
import asyncio
import os
from pathlib import Path

import asyncpg
from argon2 import PasswordHasher
from redis.asyncio import Redis

from catalog import replace_templates

ROOT = Path(__file__).parent
SIZES = {"empty": 0, "feed9": 9, "feed10": 10, "feed11": 11, "limits": 1001, "perf": 10000}


async def connect():
    url = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
    db = await asyncpg.connect(url)
    if await db.fetchval("SELECT current_database()") != "recipes_boundary":
        await db.close()
        raise RuntimeError("Use only the disposable recipes_boundary database")
    return db


async def counts(db):
    return dict(
        await db.fetchrow("""
        SELECT (SELECT count(*) FROM users) AS users,
               (SELECT count(*) FROM recipes) AS recipes,
               count(DISTINCT f.id) FILTER (WHERE NOT is_default) AS folders,
               count(fr.recipe_id) FILTER (WHERE f.name='Папка 1') AS regular,
               count(fr.recipe_id) FILTER (WHERE is_default) AS favorites
        FROM folders f JOIN users u ON u.id=f.user_id
        LEFT JOIN folder_recipes fr ON f.id=fr.folder_id WHERE login='reader67'
    """)
    )


async def load(name):
    db = await connect()
    try:
        if name == "status":
            print(await counts(db))
            return
        async with db.transaction():
            if name == "catalog":
                await db.execute("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE")
            existing = name == "catalog" and await db.fetchval("SELECT EXISTS (SELECT FROM users)")
            if existing and not await db.fetchval("""
                SELECT EXISTS (SELECT FROM recipes r JOIN users u ON r.author_id=u.id
                    WHERE u.login='author67' AND r.id=1001)
                AND NOT EXISTS (SELECT FROM recipes WHERE id=10000 AND title='Блюдо 10000')
            """):
                raise ValueError(
                    "Use an empty recipes_boundary database or the 1001-recipe dataset"
                )
            if not existing:
                await db.execute((ROOT / "reset.sql").read_text(encoding="utf8"))
            if name != "reset" and not existing:
                size = 1001 if name == "catalog" else SIZES[name]
                for key, value in [
                    ("size", str(size)),
                    ("reader", PasswordHasher().hash("Boundary67!")),
                    ("author", PasswordHasher().hash("Boundary67!")),
                ]:
                    await db.fetchval("SELECT set_config($1, $2, true)", "fixtures." + key, value)
                await db.execute((ROOT / "seed.sql").read_text(encoding="utf8"))
                expected = dict(
                    users=2,
                    recipes=size,
                    folders=49,
                    regular=99 if size >= 1001 else 0,
                    favorites=999 if size >= 1001 else 0,
                )
                actual = await counts(db)
                if actual != expected:
                    raise RuntimeError(actual)
            if name == "catalog":
                changed = await replace_templates(db)
                print("Updated template recipes:", changed)
        async with Redis.from_url(os.environ["REDIS_URL"]) as cache:
            await cache.incr("cat:version")
        print(name, await counts(db))
    finally:
        await db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load a test dataset into recipes_boundary")
    parser.add_argument("dataset", choices=[*SIZES, "catalog", "reset", "status"])
    asyncio.run(load(parser.parse_args().dataset))
