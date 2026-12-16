import csv
import os
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase, TestCase, skipUnless

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.models import Ingredient
from app.modules.catalog.ingredient_aliases_v1 import ALIASES, GROUPS
from app.modules.catalog.ingredient_seed import (
    SNAPSHOT,
    IngredientRow,
    insert_ingredients,
    load_snapshot,
    name_key,
    parse_wikidata_rows,
)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "")


class IngredientCatalogTest(TestCase):
    def test_curated_aliases_do_not_replace_distinct_products(self) -> None:
        with SNAPSHOT.open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        ids = {name_key(row["name"]): row["wikidata_id"] for row in rows}
        self.assertFalse(ALIASES.keys() & ids.keys())
        for wid, name, _ in GROUPS:
            self.assertEqual(ids[name_key(name)], wid)
        self.assertTrue({"сухое молоко", "кокосовое молоко", "томат черри"} <= ids.keys())

    def test_aliases_are_merged_on_both_download_and_reimport(self) -> None:
        data = [
            ("Q10988133", "коровье молоко"),
            ("Q1", "МОЛОКО КОРОВЬЕ"),
            ("Q8495", "молоко"),
            ("Q496696", "сухое молоко"),
        ]
        expected = [
            {"wikidata_id": "Q8495", "name": "молоко"},
            {"wikidata_id": "Q496696", "name": "сухое молоко"},
        ]
        lines = ["item,name,uses"] + [f"{wid},{name},1" for wid, name in data]
        self.assertEqual(parse_wikidata_rows(lines), expected)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "old.csv"
            with path.open("w", encoding="utf-8", newline="") as file:
                csv.writer(file).writerows([("wikidata_id", "name"), *data])
            self.assertEqual(load_snapshot(path), expected)

    def test_wikidata_csv_keeps_most_used_russian_name(self) -> None:
        lines = [
            "item,name,uses\n",
            "http://www.wikidata.org/entity/Q1,  Чёрный  перец ,10\n",
            "http://www.wikidata.org/entity/Q2,черный перец,3\n",
            'http://www.wikidata.org/entity/Q3,"Сливки, 20%",2\n',
            "http://www.wikidata.org/entity/Q4,Untranslated,1\n",
        ]

        self.assertEqual(
            parse_wikidata_rows(lines),
            [
                {"wikidata_id": "Q3", "name": "Сливки, 20%"},
                {"wikidata_id": "Q1", "name": "Чёрный перец"},
            ],
        )

    def test_snapshot_contains_unique_identifiers_and_names(self) -> None:
        ingredients = load_snapshot(SNAPSHOT)
        names = {name_key(row["name"]) for row in ingredients}
        self.assertEqual(len({row["wikidata_id"] for row in ingredients}), len(ingredients))
        self.assertEqual(len(names), len(ingredients))
        self.assertTrue({"картофель", "морковь", "молоко", "поваренная соль"} <= names)


@skipUnless(TEST_DATABASE_URL, "Set TEST_DATABASE_URL to a migrated PostgreSQL test database")
class PostgreSQLIngredientTest(IsolatedAsyncioTestCase):
    async def test_alias_migration_keeps_recipes_and_collapses_shared_links(self) -> None:
        def migrate(conn):
            migration = import_module("migrations.versions.0008_ingredient_aliases")
            with Operations.context(MigrationContext.configure(conn)):
                migration.upgrade()

        engine = create_async_engine(TEST_DATABASE_URL)
        self.addAsyncCleanup(engine.dispose)
        async with engine.connect() as conn:
            for sql in (
                "CREATE TEMP TABLE ingredients (id int PRIMARY KEY, name text, wikidata_id text)",
                "CREATE TEMP TABLE recipe_ingredients (recipe_id int, ingredient_id int "
                "REFERENCES ingredients(id), PRIMARY KEY (recipe_id, ingredient_id))",
                "INSERT INTO ingredients VALUES (3, 'молоко', 'Q8495'), "
                "(6, 'коровье молоко', 'Q10988133'), (8, 'сухое молоко', 'Q496696'), "
                "(9, 'Томат', 'Q23501')",
                "INSERT INTO recipe_ingredients VALUES (1,3),(1,6),(2,6),(2,8),(3,9)",
            ):
                await conn.execute(text(sql))
            await conn.run_sync(migrate)
            links = await conn.execute(text("SELECT * FROM recipe_ingredients ORDER BY 1, 2"))
            self.assertEqual(links.all(), [(1, 3), (2, 3), (2, 8), (3, 9)])
            names = await conn.execute(text("SELECT id, name FROM ingredients ORDER BY id"))
            self.assertEqual(names.all(), [(3, "молоко"), (8, "сухое молоко"), (9, "помидор")])

    async def test_reimport_preserves_rows_and_rejects_normalized_duplicates(self) -> None:
        engine = create_async_engine(TEST_DATABASE_URL)
        self.addAsyncCleanup(engine.dispose)
        ingredients: list[IngredientRow] = [{"wikidata_id": "Q999999998", "name": "Тестовый мёд"}]

        async with AsyncSession(engine) as session:
            self.assertEqual(await insert_ingredients(session, ingredients), 1)
            self.assertEqual(await insert_ingredients(session, ingredients), 0)
            name = await session.scalar(select(Ingredient.name).filter_by(wikidata_id="Q999999998"))
            self.assertEqual(name, "Тестовый мёд")

            with self.assertRaisesRegex(IntegrityError, "uq_ingredients_normalized_name"):
                async with session.begin_nested():
                    session.add(Ingredient(name="ТЕСТОВЫЙ МЕД"))
                    await session.flush()
