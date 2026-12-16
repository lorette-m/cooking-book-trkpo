import os
from unittest import IsolatedAsyncioTestCase, TestCase, skipUnless
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.errors import AppError
from app.models import Folder, FolderRecipe, Ingredient, MealType, User
from app.modules.feed.repository import FeedRepository
from app.modules.folders.repository import FoldersRepository
from app.modules.recipes.repository import RecipeRepository
from app.modules.recipes.schemas import RecipeInput
from app.modules.recipes.service import RecipeService
from app.modules.search.repository import SearchRepository
from app.modules.search.schemas import SearchParams
from app.schemas.recipe_card import RecipeCard

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "")


def recipe_data(**fields) -> RecipeInput:
    return RecipeInput(
        title="Тестовая карточка",
        servings=2,
        cook_time_range_id=1,
        recipe_steps=[{"step_no": 1, "description": "Перемешать"}],
        **fields,
    )


class MealInputTest(TestCase):
    def test_omitted_meal_and_explicit_null_are_distinct(self):
        old = recipe_data(ingredients=[1])
        clear = recipe_data(ingredients=[1], meal_type_id=None)
        self.assertNotIn("meal_type_id", RecipeRepository._columns(old))
        self.assertIsNone(RecipeRepository._columns(clear)["meal_type_id"])


@skipUnless(TEST_DATABASE_URL, "Set TEST_DATABASE_URL to a migrated PostgreSQL test database")
class RecipeCardTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        engine = create_async_engine(TEST_DATABASE_URL)
        self.addAsyncCleanup(engine.dispose)
        self.session = AsyncSession(engine, expire_on_commit=False)
        self.addAsyncCleanup(self.session.close)

    async def remove_author(self, user):
        await self.session.rollback()
        await self.session.delete(user)
        await self.session.commit()

    async def test_all_lists_share_the_same_card(self):
        session = self.session
        ids = list(await session.scalars(select(Ingredient.id).order_by(Ingredient.id).limit(2)))
        self.assertEqual(len(ids), 2, "Run python -m app.cli seed-ingredients before testing")
        user = User(login=uuid4().hex, password_hash="test")
        session.add(user)
        await session.flush()
        folder = Folder(name="На ужин", user_id=user.id)
        session.add(folder)
        repo = RecipeRepository(session)
        data = recipe_data(
            ingredients=ids[::-1],
            cuisine_id=4,
            meal_type_id=2,
            diet_tags=[4, 2],
            dish_categories=[2, 1],
        )
        recipe = await repo.create(user.id, data)
        simple = await repo.create(user.id, recipe_data(ingredients=ids[:1]))
        session.add(FolderRecipe(folder_id=folder.id, recipe_id=recipe.id))
        await session.commit()
        self.addAsyncCleanup(self.remove_author, user)

        feed = FeedRepository(session)
        expected, basic = await feed.get_cards([recipe.id, simple.id])
        block, cursor = await feed.list_block("0" * 32, None, (2, 4))
        while expected not in block and cursor is not None:
            block, cursor = await feed.list_block(cursor.seed, cursor, (2, 4))
        self.assertIn(expected, block)
        self.assertEqual(expected.ingredients, ids)
        self.assertEqual(expected.diet_tags, [2, 4])
        self.assertEqual(expected.dish_categories, [1, 2])
        self.assertEqual(expected.cuisine_id, 4)
        self.assertEqual(expected.meal_type_id, 2)
        self.assertEqual(basic.diet_tags, [])
        self.assertEqual(basic.dish_categories, [])
        self.assertIsNone(basic.cuisine_id)
        self.assertIsNone(basic.meal_type_id)
        self.assertEqual(await session.scalar(select(MealType.name).filter_by(id=2)), "Обед")
        folder_rows = await FoldersRepository(session).list_recipes(folder.id, 10, 0)
        self.assertEqual([RecipeCard(**row) for row in folder_rows], [expected])
        await session.commit()

        mine, total = await repo.list_my(user.id, 1, 10)
        self.assertEqual(total, 2)
        self.assertEqual(mine, [basic, expected])
        await session.commit()

        search = SearchRepository(session)
        page, _ = await search.search(
            SearchParams(q=recipe.title, ingredients=ids, diet_tags=[2, 4])
        )
        self.assertIn(expected, page)
        await session.commit()
        detail = await search.get_detail(recipe.id)
        self.assertEqual(RecipeCard.model_validate(detail.model_dump()), expected)
        self.assertEqual(detail.recipe_steps[0].description, "Перемешать")

    async def test_unknown_meal_is_rejected(self):
        ingredient_id = await self.session.scalar(select(Ingredient.id).limit(1))
        data = recipe_data(ingredients=[ingredient_id], meal_type_id=999)
        with self.assertRaises(AppError) as ctx:
            await RecipeService(self.session).create(1, data)
        self.assertEqual(ctx.exception.status_code, 422)
        self.assertEqual(ctx.exception.field, "meal_type_id")
