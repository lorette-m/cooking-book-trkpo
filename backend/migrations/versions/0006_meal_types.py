"""Справочник приёмов пищи. У существующих рецептов выбор остаётся пустым."""

import sqlalchemy as sa
from alembic import op

revision = "0006_meal_types"
down_revision = "0005_search_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    meals = op.create_table(
        "meal_types",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("name", sa.String(30), nullable=False),
        sa.CheckConstraint("name = btrim(name) AND name <> ''", name="ck_meal_types_name"),
        sa.UniqueConstraint("name", name="uq_meal_types_name"),
    )
    op.bulk_insert(
        meals,
        [
            {"id": 1, "name": "Завтрак"},
            {"id": 2, "name": "Обед"},
            {"id": 3, "name": "Ужин"},
            {"id": 4, "name": "Перекус"},
        ],
    )
    op.add_column("recipes", sa.Column("meal_type_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_recipes_meal_type_id", "recipes", "meal_types", ["meal_type_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("fk_recipes_meal_type_id", "recipes", type_="foreignkey")
    op.drop_column("recipes", "meal_type_id")
    op.drop_table("meal_types")
