"""Общие поля карточки для всех списков рецептов и детального просмотра."""

from sqlalchemy import Integer, func, select
from sqlalchemy.dialects.postgresql import array
from sqlalchemy.orm import InstrumentedAttribute

from app.models.recipe import Recipe, RecipeCategory, RecipeDietTag, RecipeIngredient


def _related_ids(recipe_id: InstrumentedAttribute[int], item_id: InstrumentedAttribute[int]):
    # Агрегируем каждую связь отдельно, чтобы теги не дублировали ингредиенты.
    ids = (
        select(func.array_agg(item_id).aggregate_order_by(item_id))
        .where(recipe_id == Recipe.id)
        .correlate(Recipe)
        .scalar_subquery()
    )
    return func.coalesce(ids, array([], type_=Integer))


CARD_COLUMNS = (
    Recipe.id,
    Recipe.author_id,
    Recipe.title,
    Recipe.photo_key,
    Recipe.cook_time_range_id,
    Recipe.servings,
    Recipe.meal_type_id,
    Recipe.cuisine_id,
    _related_ids(RecipeIngredient.recipe_id, RecipeIngredient.ingredient_id).label("ingredients"),
    _related_ids(RecipeCategory.recipe_id, RecipeCategory.category_id).label("dish_categories"),
    _related_ids(RecipeDietTag.recipe_id, RecipeDietTag.diet_tag_id).label("diet_tags"),
)
