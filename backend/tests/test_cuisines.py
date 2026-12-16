import os
from unittest import IsolatedAsyncioTestCase, skipUnless

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.models import Cuisine

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "")


@skipUnless(TEST_DATABASE_URL, "Set TEST_DATABASE_URL to a migrated PostgreSQL test database")
class CuisineTest(IsolatedAsyncioTestCase):
    async def test_cuisine_names_fit_the_limit(self):
        engine = create_async_engine(TEST_DATABASE_URL)
        self.addAsyncCleanup(engine.dispose)
        async with engine.connect() as conn:
            names = dict((await conn.execute(select(Cuisine.id, Cuisine.name))).all())
            limit = await conn.scalar(
                text(
                    "SELECT character_maximum_length FROM information_schema.columns "
                    "WHERE table_schema = current_schema() AND table_name = 'cuisines' "
                    "AND column_name = 'name'"
                )
            )
        self.assertEqual(limit, 20)
        self.assertEqual(len(names), 20)
        self.assertEqual(names[17], "Средиземноморская")
        self.assertTrue(all(0 < len(name) <= 20 for name in names.values()))
