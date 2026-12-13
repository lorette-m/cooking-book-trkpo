\set ON_ERROR_STOP on

BEGIN;

CREATE TEMP TABLE demo_author ON COMMIT DROP AS
SELECT :'author_login'::text AS login;

CREATE TEMP TABLE demo_recipes (
    title text PRIMARY KEY,
    cuisine text NOT NULL,
    category text NOT NULL,
    cook_time text NOT NULL,
    servings integer NOT NULL,
    ingredients text[] NOT NULL,
    tags text[] NOT NULL,
    steps text[] NOT NULL
) ON COMMIT DROP;

INSERT INTO demo_recipes VALUES
    ('Борщ с говядиной', 'Украинская кухня', 'первое блюдо', 'больше 60 мин', 6,
     ARRAY['говядина', 'свёкла', 'картофель', 'капуста', 'морковь', 'лук'],
     ARRAY['безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Сварите бульон из говядины до мягкости мяса.',
           'Добавьте нарезанные картофель и капусту, отдельно потушите свёклу с морковью и луком.',
           'Переложите овощи в бульон и варите до мягкости картофеля.']),
    ('Суп из чечевицы с морковью', 'Турецкая кухня', 'первое блюдо', '30-60 мин', 4,
     ARRAY['чечевица', 'морковь', 'лук', 'чеснок', 'оливковое масло', 'лимон'],
     ARRAY['веганское', 'вегетарианское', 'безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Обжарьте нарезанные лук, чеснок и морковь в оливковом масле.',
           'Добавьте промытую чечевицу и воду, варите до мягкости и подайте с лимоном.']),
    ('Салат из огурцов и помидоров', 'Средиземноморская кухня', 'салат', 'до 15 мин', 2,
     ARRAY['огурец', 'помидор', 'лук', 'оливковое масло', 'лимон'],
     ARRAY['веганское', 'вегетарианское', 'безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Нарежьте огурцы и помидоры, лук нарежьте тонкими полукольцами.',
           'Смешайте овощи с оливковым маслом и лимонным соком.']),
    ('Рис с морковью и яйцом', 'Азиатская кухня', 'горячее блюдо', '15-30 мин', 2,
     ARRAY['рис', 'морковь', 'яйцо', 'лук', 'оливковое масло'],
     ARRAY['вегетарианское', 'безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Отварите рис и дайте ему немного остыть.',
           'Обжарьте морковь и лук, добавьте яйцо и перемешайте до готовности.',
           'Выложите рис в сковороду и прогрейте всё вместе.']),
    ('Картофель со сливками', 'Французская кухня', 'горячее блюдо', '30-60 мин', 4,
     ARRAY['картофель', 'сливки', 'чеснок', 'сливочное масло'],
     ARRAY['вегетарианское', 'безглютеновое', 'безалкогольное'],
     ARRAY['Нарежьте картофель тонкими кружками и уложите в смазанную форму.',
           'Залейте сливками с чесноком и запекайте при 180 °C до мягкости.']),
    ('Говядина, тушённая с морковью', 'Русская кухня', 'горячее блюдо', 'больше 60 мин', 4,
     ARRAY['говядина', 'морковь', 'лук', 'оливковое масло'],
     ARRAY['безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Обжарьте кусочки говядины в масле и добавьте лук с морковью.',
           'Влейте немного воды и тушите под крышкой до мягкости мяса.']),
    ('Запечённая свёкла с чесноком', 'Грузинская кухня', 'закуска', '30-60 мин', 3,
     ARRAY['свёкла', 'чеснок', 'оливковое масло', 'лимон'],
     ARRAY['веганское', 'вегетарианское', 'безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Нарежьте свёклу дольками, смажьте маслом и запекайте при 200 °C до мягкости.',
           'Смешайте тёплую свёклу с чесноком и лимонным соком.']),
    ('Овсяная каша с яблоком', 'Европейская кухня', 'горячее блюдо', 'до 15 мин', 2,
     ARRAY['овсяные хлопья', 'молоко', 'яблоко', 'мёд'],
     ARRAY['вегетарианское', 'безалкогольное'],
     ARRAY['Сварите овсяные хлопья на молоке, помешивая.',
           'Добавьте нарезанное яблоко и мёд перед подачей.']),
    ('Банановое овсяное печенье', 'Американская кухня', 'десерт', '15-30 мин', 4,
     ARRAY['банан', 'овсяные хлопья', 'яблоко'],
     ARRAY['веганское', 'вегетарианское', 'безлактозное', 'безалкогольное'],
     ARRAY['Разомните банан, смешайте с хлопьями и тёртым яблоком.',
           'Выложите смесь ложкой на противень и выпекайте при 180 °C около 15 минут.']),
    ('Домашний лимонад', 'Европейская кухня', 'напиток', 'до 15 мин', 4,
     ARRAY['лимон', 'сахар'],
     ARRAY['веганское', 'вегетарианское', 'безлактозное', 'безглютеновое', 'безалкогольное'],
     ARRAY['Выжмите лимонный сок и растворите в нём сахар.',
           'Разбавьте холодной водой и перемешайте.']);

DO $$
DECLARE
    author_login text;
    demo_author_id integer;
    demo_recipe record;
    new_recipe_id integer;
    ingredient_name text;
    tag_name text;
    ingredient_ref integer;
    tag_ref integer;
    category_ref integer;
    cuisine_ref integer;
    cook_time_ref integer;
    inserted_count integer := 0;
BEGIN
    SELECT login INTO author_login FROM demo_author;

    SELECT id INTO demo_author_id
    FROM users
    WHERE login = author_login
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Автор с логином % не найден. Зарегистрируйте его локально.', author_login;
    END IF;

    FOR demo_recipe IN SELECT * FROM demo_recipes ORDER BY title LOOP
        IF EXISTS (
            SELECT 1 FROM recipes WHERE author_id = demo_author_id AND title = demo_recipe.title
        ) THEN
            CONTINUE;
        END IF;

        SELECT id INTO STRICT cuisine_ref FROM cuisines WHERE name = demo_recipe.cuisine;
        SELECT id INTO STRICT category_ref FROM dish_categories WHERE name = demo_recipe.category;
        SELECT id INTO STRICT cook_time_ref FROM cook_time_ranges WHERE name = demo_recipe.cook_time;

        INSERT INTO recipes (author_id, title, servings, cook_time_range_id, cuisine_id)
        VALUES (demo_author_id, demo_recipe.title, demo_recipe.servings, cook_time_ref, cuisine_ref)
        RETURNING id INTO new_recipe_id;

        INSERT INTO recipe_categories (recipe_id, category_id) VALUES (new_recipe_id, category_ref);

        FOREACH ingredient_name IN ARRAY demo_recipe.ingredients LOOP
            SELECT min(id) INTO ingredient_ref FROM ingredients WHERE name = ingredient_name;
            IF ingredient_ref IS NULL THEN
                RAISE EXCEPTION 'Ингредиент «%» отсутствует в справочнике.', ingredient_name;
            END IF;
            INSERT INTO recipe_ingredients (recipe_id, ingredient_id) VALUES (new_recipe_id, ingredient_ref);
        END LOOP;

        FOREACH tag_name IN ARRAY demo_recipe.tags LOOP
            SELECT id INTO STRICT tag_ref FROM diet_tags WHERE name = tag_name;
            INSERT INTO recipe_diet_tags (recipe_id, diet_tag_id) VALUES (new_recipe_id, tag_ref);
        END LOOP;

        INSERT INTO recipe_steps (recipe_id, step_no, description)
        SELECT new_recipe_id, step_no::integer, description
        FROM unnest(demo_recipe.steps) WITH ORDINALITY AS step(description, step_no);

        inserted_count := inserted_count + 1;
    END LOOP;

    RAISE NOTICE 'Добавлено рецептов: %. Уже были у автора: %.', inserted_count, 10 - inserted_count;
END
$$;

COMMIT;
