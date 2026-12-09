"""Единый файл констант: лимиты из НФТ и сроки жизни токенов (HLD, раздел 9)."""

from datetime import timedelta

# --- Аккаунт (F_Auth_1, NF_Limit_38) ---
LOGIN_MIN_LEN = 3
LOGIN_MAX_LEN = 32
PASSWORD_MIN_LEN = 8
PASSWORD_MAX_LEN = 64

# --- Токены ---
ACCESS_TOKEN_TTL = timedelta(minutes=15)
REFRESH_TOKEN_TTL = timedelta(days=30)

# --- Папки (F_Fav_1–7, NF_Limit_44, 46, 47) ---
FAVORITES_FOLDER_NAME = "Избранное"
FOLDER_NAME_MIN_LEN = 1
FOLDER_NAME_MAX_LEN = 150
MAX_USER_FOLDERS = 50  # пользовательских, без «Избранного»
MAX_FAVORITES_RECIPES = 1000  # рецептов в «Избранном»
MAX_FOLDER_RECIPES = 100  # рецептов в пользовательской папке

# --- Пагинация (по умолчанию страницы по 3, подгрузка блоками по 10) ---
DEFAULT_PER_PAGE = 3
MAX_PER_PAGE = 50
DICT_INGREDIENTS_LIMIT = 50
DICTIONARY_NAME_MAX_LEN = 30
DICTIONARY_CACHE_TTL_SECONDS = 3600
CATALOG_CACHE_TTL_SECONDS = 60
REDIS_TIMEOUT_SECONDS = 0.05

RECIPE_TITLE_MIN_LEN = 3
RECIPE_TITLE_MAX_LEN = 150
RECIPE_MAX_INGREDIENTS = 30
RECIPE_MAX_STEPS = 50
RECIPE_MAX_CATEGORIES = 2
RECIPE_MAX_DIET_TAGS = 5
POSTGRES_INTEGER_MAX = 2**31 - 1
RECIPE_SERVINGS_MIN = 1
RECIPE_SERVINGS_MAX = 1000
STEP_DESCRIPTION_MAX_LEN = 5000
