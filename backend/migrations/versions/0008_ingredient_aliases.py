"""Объединить синонимы и сохранить состав существующих рецептов."""

import sqlalchemy as sa
from alembic import op

from app.modules.catalog.ingredient_aliases_v1 import GROUPS, name_key

revision = "0008_ingredient_aliases"
down_revision = "0007_cuisine_names"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    # В разных установках у одного и того же ингредиента разные числовые ID.
    rows = conn.execute(sa.text("SELECT id, name FROM ingredients"))
    ids = {name_key(name): id_ for id_, name in rows}
    for wikidata_id, name, aliases in GROUPS:
        duplicates = [ids[name_key(alias)] for alias in aliases if name_key(alias) in ids]
        if not duplicates:
            continue
        target = ids.get(name_key(name))
        if target is None:
            # Частичный импорт мог содержать только синоним. Сохраняем его ID.
            target = duplicates.pop(0)
            conn.execute(
                sa.text("UPDATE ingredients SET name=:name, wikidata_id=:wid WHERE id=:id"),
                {"name": name, "wid": wikidata_id, "id": target},
            )

        for source in duplicates:
            conn.execute(
                sa.text(
                    "INSERT INTO recipe_ingredients (recipe_id, ingredient_id) "
                    "SELECT recipe_id, :target FROM recipe_ingredients WHERE ingredient_id=:source "
                    "ON CONFLICT (recipe_id, ingredient_id) DO NOTHING"
                ),
                {"source": source, "target": target},
            )
            conn.execute(
                sa.text("DELETE FROM recipe_ingredients WHERE ingredient_id=:id"), {"id": source}
            )
            conn.execute(sa.text("DELETE FROM ingredients WHERE id=:id"), {"id": source})


def downgrade() -> None:
    # Схема не менялась. Восстановить исходный выбор между синонимами можно только из копии.
    pass
