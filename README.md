# Cooking Book

Каталог рецептов с интерфейсом на React, API на FastAPI и базой PostgreSQL.

## GitHub Flow

1. Создайте ветку от актуальной `main` и добавьте ключ карточки Jira в имя ветки и сообщения коммитов.
2. Откройте pull request в `main`, приложите ссылку на карточку и укажите результат проверок. Переведите карточку в статус «В процессе проверки».
3. Разрешите замечания ревью и выполните squash merge после выполнения критериев готовности.

## Критерии готовности

- Получено одно независимое одобрение последнего состояния PR.
- Обязательные автоматические проверки прошли.
- Из чистого клона собирается и запускается затронутая часть проекта.
- Существующие пользовательские сценарии работают после изменения.

После слияния укажите в карточке ссылку на PR и переведите её в статус «Готово», если выполнены все её критерии приёмки.

[Правила проекта](CODING_GUIDELINES.md)

## Тестовые данные

Для демонстрации поиска, фильтров и ленты загрузите 1 001 рецепт в тестовую базу `recipes_boundary`. На стенде из инструкции выполните

```sh
docker exec trkpo67-check python /data/boundaries/load.py catalog
```

На пустой базе после миграций и загрузки ингредиентов команда создаёт аккаунты `reader67` и `author67`. В существующем наборе `limits` она заменяет шаблонные рецепты автора `author67` с сохранением ID и связей с папками. Повторная загрузка `catalog` пропускает уже обновлённые блюда. Для демонстрации ищите «Ризотто», «Смузи» или выберите ингредиент «лосось».

- [Инструкция по загрузке тестовых данных](https://docs.google.com/document/d/19J3gNOFTMTrg6uBbB_NufGeNyu_Ys3dr5HpmvuqhVHg/edit)

## Запуск API и PostgreSQL

Из корня репозитория в Bash (WSL или macOS) выполните:

```bash
test -f backend/.env || cp backend/.env.example backend/.env
docker compose up -d --build api
```

Для dev-режима выполните `docker compose -f compose.yaml -f compose.dev.yaml up -d --build api`. В обоих режимах сервис `migrate` применяет миграции Alembic, загружает справочник ингредиентов и настраивает хранилище MinIO. После его успешного завершения запускается API. Документация доступна по адресу <http://localhost:8000/docs>.

## Запуск клиента

В отдельном терминале из корня репозитория запустите клиент с Node.js 22:

```bash
cd frontend
npm ci
npm run dev
```

Откройте <http://localhost:5173>. Vite передаёт запросы `/api/v1` в FastAPI, а просмотры изображений по `/storage` — в MinIO. Для загрузки файла браузер использует подписанный адрес MinIO на порту 9000. Первый запуск Compose может занять несколько минут из-за сборки MinIO.

Чтобы проверить интеграцию, зарегистрируйтесь, загрузите фотографию в редакторе и проверьте, что загруженное изображение открывается по пути `/storage/…` на том же адресе, что и клиент. Если ранее включали режим макета, удалите ключ `use_mock` из localStorage и запустите Vite без `VITE_USE_MOCK=true`.

## Восстановление стартового снимка

В справочнике остаются только основные названия из [списка синонимов](backend/app/modules/catalog/ingredient_aliases_v1.py). Миграция `0008_ingredient_aliases` переносит связи с рецептами на основной ингредиент. Если в составе были оба варианта, остаётся одна запись. Перед обновлением сохраните резервную копию базы. Откат миграции не разделяет объединённые записи.

[SQL-снимок](database/base.sql) создан в PostgreSQL 16.16 на ревизии `0003_ingredients`. В нём 769 ингредиентов, таблицы пользователей, сессий, папок и рецептов пусты. Восстанавливайте его в отдельную пустую базу. Для первого восстановления можно создать базу `recipes_base`:

```bash
docker compose up -d --wait postgres
docker compose exec -T postgres createdb -U recipes recipes_base
docker compose exec -T postgres psql -X -v ON_ERROR_STOP=1 --single-transaction -U recipes -d recipes_base < database/base.sql
docker compose exec -T postgres psql -U recipes -d recipes_base -c 'SELECT version_num FROM alembic_version; SELECT count(*) FROM ingredients;'
```

Чтобы запустить API с этой базой, в `backend/.env` задайте `DATABASE_URL=postgresql+asyncpg://recipes:recipes@postgres:5432/recipes_base` и выполните `docker compose up -d --build api` с основным файлом Compose. Dev-конфигурация задаёт собственный URL для базы `recipes`. При старте Alembic обновит схему снимка до текущей ревизии. Повторный импорт сохранит идентификаторы существующих ингредиентов.

## Обновление существующей dev-базы

Запускайте Compose в том же проекте и с тем же томом PostgreSQL. До обновления сохраните копию своей базы:

```bash
docker compose up -d --wait postgres
docker compose exec -T postgres pg_dump -U recipes -d recipes -Fc > "recipes-before-upgrade-$(date +%Y%m%d-%H%M%S).dump"
docker compose exec -T postgres psql -U recipes -d recipes -c '\dt'
```

Если база уже ведётся через Alembic, обычный запуск dev-режима применит оставшиеся миграции. Для старой базы, созданной через `app.dev_schema` до перехода на Alembic, сначала сверьте структуру таблиц, ограничений и индексов с [первой миграцией](backend/migrations/versions/0001_users_auth_folders.py). Если схема соответствует именно этой ревизии (таблицы `users`, `refresh_tokens`, `folders`) и таблицы `alembic_version` ещё нет, однократно отметьте начальную ревизию:

```bash
docker compose -f compose.yaml -f compose.dev.yaml run --rm --no-deps migrate sh -ec 'pip install -r requirements.txt && alembic stamp 0001_users_auth_folders'
```

Затем запустите `docker compose -f compose.yaml -f compose.dev.yaml up -d --build api`. Проверьте ревизию и наличие прежних пользователей и папок:

```bash
docker compose exec -T postgres psql -U recipes -d recipes -c 'SELECT version_num FROM alembic_version; SELECT count(*) FROM users; SELECT count(*) FROM folders;'
```
