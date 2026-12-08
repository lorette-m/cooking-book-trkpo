from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock

from app.core.constants import MAX_FAVORITES_RECIPES, MAX_FOLDER_RECIPES, MAX_USER_FOLDERS
from app.core.errors import AppError
from app.modules.folders.router import add_recipe_to_folder
from app.modules.folders.service import FoldersService


class FolderMembershipTest(IsolatedAsyncioTestCase):
    async def test_membership_is_independent_in_each_folder(self) -> None:
        session = AsyncMock()
        service = FoldersService(session)
        recipes: set[tuple[int, int]] = set()
        service.repo = AsyncMock()
        service.repo.get_owned.side_effect = lambda folder_id, _: SimpleNamespace(
            id=folder_id, is_default=folder_id == 1
        )
        service.repo.recipe_exists.return_value = True
        service.repo.count_recipes.return_value = 0
        service.repo.has_recipe.side_effect = lambda folder_id, recipe_id: (
            (
                folder_id,
                recipe_id,
            )
            in recipes
        )
        service.repo.add_recipe.side_effect = lambda folder_id, recipe_id: recipes.add(
            (folder_id, recipe_id)
        )
        service.repo.remove_recipe.side_effect = lambda folder_id, recipe_id: recipes.discard(
            (folder_id, recipe_id)
        )

        await service.add_recipe(7, 2, 42)
        await service.add_recipe(7, 2, 42)
        self.assertEqual(recipes, {(2, 42)})
        service.repo.add_recipe.assert_awaited_once_with(2, 42)

        await service.add_recipe(7, 1, 42)
        self.assertEqual(recipes, {(1, 42), (2, 42)})

        await service.remove_recipe(7, 1, 42)
        await service.remove_recipe(7, 1, 42)
        self.assertEqual(recipes, {(2, 42)})

    async def test_cannot_add_to_another_users_folder(self) -> None:
        service = FoldersService(AsyncMock())
        service.repo = AsyncMock()
        service.repo.get_owned.return_value = None

        with self.assertRaises(AppError) as error:
            await service.add_recipe(7, 2, 42)

        self.assertEqual(error.exception.status_code, 404)
        service.repo.get_owned.assert_awaited_once_with(2, 7)
        service.repo.add_recipe.assert_not_awaited()

    async def test_cannot_rename_or_delete_favorites(self) -> None:
        session = AsyncMock()
        service = FoldersService(session)
        service.repo = AsyncMock()
        service.repo.get_owned.return_value = SimpleNamespace(id=1, is_default=True)

        with self.assertRaises(AppError) as rename_error:
            await service.rename_folder(7, 1, "Новая папка")
        with self.assertRaises(AppError) as delete_error:
            await service.delete_folder(7, 1)

        self.assertEqual(rename_error.exception.status_code, 403)
        self.assertEqual(delete_error.exception.status_code, 403)
        service.repo.delete.assert_not_awaited()
        session.commit.assert_not_awaited()

    async def test_custom_folder_limit(self) -> None:
        service = FoldersService(AsyncMock())
        service.repo = AsyncMock()
        service.repo.count_custom.return_value = MAX_USER_FOLDERS

        with self.assertRaises(AppError) as error:
            await service.create_folder(7, "Новая папка")

        self.assertEqual(error.exception.code, "FOLDERS_LIMIT_EXCEEDED")
        service.repo.create.assert_not_awaited()

    async def test_recipe_limits_for_custom_folders_and_favorites(self) -> None:
        service = FoldersService(AsyncMock())
        service.repo = AsyncMock()
        service.repo.recipe_exists.return_value = True
        service.repo.has_recipe.return_value = False

        for is_default, limit, error_code in (
            (False, MAX_FOLDER_RECIPES, "FOLDER_RECIPES_LIMIT_EXCEEDED"),
            (True, MAX_FAVORITES_RECIPES, "FAVORITES_LIMIT_EXCEEDED"),
        ):
            with self.subTest(is_default=is_default):
                service.repo.get_owned.return_value = SimpleNamespace(id=1, is_default=is_default)
                service.repo.count_recipes.return_value = limit

                with self.assertRaises(AppError) as error:
                    await service.add_recipe(7, 1, 42)

                self.assertEqual(error.exception.code, error_code)

        service.repo.add_recipe.assert_not_awaited()

    async def test_add_recipe_returns_no_content(self) -> None:
        service = AsyncMock()

        response = await add_recipe_to_folder(2, 42, 7, service)

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.body, b"")
        service.add_recipe.assert_awaited_once_with(7, 2, 42)
