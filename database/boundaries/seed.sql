DO $$
BEGIN
    IF current_database() <> 'recipes_boundary'
       OR current_setting('fixtures.size')::int NOT IN (0, 9, 10, 11, 1001, 10000)
       OR (SELECT count(*) FROM ingredients) < 30 THEN
        RAISE EXCEPTION 'Check database, dataset and ingredient seed';
    END IF;
END $$;

INSERT INTO users (login, password_hash)
VALUES ('reader67', current_setting('fixtures.reader')),
       ('author67', current_setting('fixtures.author'));

INSERT INTO folders (user_id, name, is_default)
SELECT id, 'Избранное', true FROM users ORDER BY id;

INSERT INTO folders (user_id, name)
SELECT id, 'Папка ' || n FROM users CROSS JOIN generate_series(1, 49) n
WHERE login = 'reader67' ORDER BY n;

CREATE TEMP TABLE fixture_ids ON COMMIT DROP AS
SELECT ARRAY(SELECT id FROM ingredients ORDER BY id LIMIT 30) AS ingredients,
       ARRAY(SELECT id FROM cook_time_ranges ORDER BY id) AS times,
       ARRAY(SELECT id FROM cuisines ORDER BY id) AS cuisines,
       ARRAY(SELECT id FROM meal_types ORDER BY id) AS meals,
       ARRAY(SELECT id FROM dish_categories ORDER BY id) AS categories,
       ARRAY(SELECT id FROM diet_tags ORDER BY id) AS tags;

INSERT INTO recipes (author_id, title, servings, cook_time_range_id, cuisine_id, meal_type_id)
SELECT u.id,
       CASE WHEN n = 1 THEN 'Суп'
            WHEN n = 2 THEN repeat('Я', 150)
            WHEN n <= 4 THEN 'Дубль'
            WHEN n <= 7 THEN 'Тройка ' || n
            WHEN n <= 11 THEN 'Квартет ' || n
            ELSE 'Блюдо ' || n END,
       CASE WHEN n = 2 THEN 1000 ELSE 1 END,
       times[1 + (n-1) % 4], cuisines[1 + (n-1) % 20], meals[1 + (n-1) % cardinality(meals)]
FROM users u CROSS JOIN fixture_ids
CROSS JOIN generate_series(1, current_setting('fixtures.size')::int) n
WHERE login = 'author67' ORDER BY n;

INSERT INTO recipe_ingredients (recipe_id, ingredient_id)
SELECT r.id, d.ingredients[k]
FROM recipes r CROSS JOIN fixture_ids d
CROSS JOIN LATERAL generate_series(1, CASE WHEN r.id = 2 THEN 30 ELSE 1 END) k;

INSERT INTO recipe_steps (recipe_id, step_no, description)
SELECT id, k, CASE WHEN id = 2 AND k = 50 THEN repeat('ш', 5000) ELSE 'Шаг ' || k END
FROM recipes CROSS JOIN LATERAL generate_series(1, CASE WHEN id = 2 THEN 50 ELSE 1 END) k;

INSERT INTO recipe_categories (recipe_id, category_id)
SELECT id, categories[1 + (id-1) % 6] FROM recipes CROSS JOIN fixture_ids
UNION ALL SELECT id, categories[1] FROM recipes CROSS JOIN fixture_ids WHERE id = 2;

INSERT INTO recipe_diet_tags (recipe_id, diet_tag_id)
SELECT id, tags[k] FROM recipes
CROSS JOIN fixture_ids
CROSS JOIN LATERAL generate_series(1, CASE WHEN id = 2 THEN 5 ELSE 1 END) k
WHERE id % 2 = 0;

INSERT INTO folder_recipes (folder_id, recipe_id)
SELECT f.id, r.id FROM folders f
JOIN users u ON u.id = f.user_id
JOIN recipes r ON (f.is_default AND r.id <= 999) OR (f.name = 'Папка 1' AND r.id <= 99)
WHERE u.login = 'reader67' AND current_setting('fixtures.size')::int >= 1001;
