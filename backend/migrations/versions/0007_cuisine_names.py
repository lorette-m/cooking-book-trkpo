"""Ограничить названия кухонь 20 символами, сохранив привязки рецептов."""

import sqlalchemy as sa
from alembic import op

revision = "0007_cuisine_names"
down_revision = "0006_meal_types"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE cuisines SET name = 'Средиземноморская' "
        "WHERE name = 'Средиземноморская кухня'"
    )
    op.alter_column("cuisines", "name", existing_type=sa.String(30), type_=sa.String(20))


def downgrade() -> None:
    op.alter_column("cuisines", "name", existing_type=sa.String(20), type_=sa.String(30))
    op.execute(
        "UPDATE cuisines SET name = 'Средиземноморская кухня' "
        "WHERE name = 'Средиземноморская'"
    )
