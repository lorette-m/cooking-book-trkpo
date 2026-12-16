from dishes import catalog


async def replace_templates(db):
    rows = await db.fetch("""
        SELECT r.id FROM recipes r JOIN users u ON u.id = r.author_id
        WHERE u.login = 'author67' AND r.id BETWEEN 1 AND 1001
          AND r.updated_at = r.created_at AND r.photo_key IS NULL
          AND r.title = CASE
              WHEN r.id = 1 THEN 'Суп'
              WHEN r.id = 2 THEN repeat('Я', 150)
              WHEN r.id <= 4 THEN 'Дубль'
              WHEN r.id <= 7 THEN 'Тройка ' || r.id
              WHEN r.id <= 11 THEN 'Квартет ' || r.id
              ELSE 'Блюдо ' || r.id END
          AND EXISTS (SELECT 1 FROM recipe_steps s WHERE s.recipe_id=r.id
                      AND s.step_no=1 AND s.description='Шаг 1')
        FOR UPDATE OF r
    """)
    ids = {row["id"] for row in rows}
    if not ids:
        return 0

    async def lookup(table):
        return {
            row["name"]: row["id"]
            for row in await db.fetch(f"SELECT id, name FROM {table} ORDER BY id DESC")
        }

    times = await lookup("cook_time_ranges")
    cuisines = await lookup("cuisines")
    meals = await lookup("meal_types")
    ingredients = await lookup("ingredients")
    categories = await lookup("dish_categories")
    tags = await lookup("diet_tags")
    updates = []
    links = {
        "recipe_ingredients": [],
        "recipe_categories": [],
        "recipe_diet_tags": [],
        "recipe_steps": [],
    }
    for rid, (dish, title, foods, steps) in enumerate(catalog(), start=1):
        if rid not in ids:
            continue
        updates.append(
            (
                rid,
                title,
                dish.servings,
                times[dish.duration],
                cuisines[dish.cuisine],
                meals[dish.meal],
            )
        )
        links["recipe_ingredients"].extend((rid, ingredients[name]) for name in foods)
        links["recipe_categories"].append((rid, categories[dish.category]))
        links["recipe_diet_tags"].extend(
            (rid, tags[name]) for name in (*dish.tags, "безалкогольное")
        )
        links["recipe_steps"].extend((rid, n, step) for n, step in enumerate(steps, start=1))

    await db.executemany(
        """
        UPDATE recipes SET title=$2, servings=$3, cook_time_range_id=$4,
            cuisine_id=$5, meal_type_id=$6, updated_at=now() WHERE id=$1
    """,
        updates,
    )
    columns = {
        "recipe_ingredients": ("recipe_id", "ingredient_id"),
        "recipe_categories": ("recipe_id", "category_id"),
        "recipe_diet_tags": ("recipe_id", "diet_tag_id"),
        "recipe_steps": ("recipe_id", "step_no", "description"),
    }
    for table, records in links.items():
        await db.execute(f"DELETE FROM {table} WHERE recipe_id = ANY($1::int[])", list(ids))
        await db.copy_records_to_table(table, records=records, columns=columns[table])
    return len(ids)
