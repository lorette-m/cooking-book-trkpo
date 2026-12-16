export interface DictItem { id: number; name: string }
export interface DictResponse { items: DictItem[] }

export interface User { id: number; login: string; diet_tags: number[] }
export interface Tokens { access_token: string; refresh_token: string }

// До обновления API и в старых ответах кэша новые поля списка могут отсутствовать.
export interface RecipeCard extends Pick<RecipeInput, 'title' | 'photo_key' | 'cook_time_range_id' | 'servings'> {
  id: number;
  author_id: number;
  ingredients?: number[];
  dish_categories?: number[];
  diet_tags?: number[];
  cuisine_id?: number | null;
  meal_type_id?: number | null;
}
export interface Page<T> { items: T[]; total: number; page: number; per_page: number }
export interface FeedPage { items: RecipeCard[]; next_cursor: string | null }

export interface RecipeStep { step_no: number; description: string; photo_key: string | null }
export interface RecipeInput {
  title: string;
  ingredients: number[];
  photo_key: string | null;
  diet_tags: number[];
  dish_categories: number[];
  meal_type_id?: number | null;
  cuisine_id: number | null;
  cook_time_range_id: number;
  servings: number;
  recipe_steps: RecipeStep[];
}
export interface Recipe extends RecipeInput { id: number; author_id: number; created_at: string; updated_at: string }

export interface Folder { id: number; user_id: number; name: string; is_default: boolean }

export interface RecipeSearchParams {
  ingredients?: number[];
  cook_time_range_id?: number;
  cuisines?: number[];
  diet_tags?: number[];
  dish_categories?: number[];
  q?: string;
  page?: number;
  per_page?: number;
}

export const FAVORITES_NAME = 'Избранное';

export const LIMITS = {
  searchMin: 3,
  searchMax: 150,
  searchCuisines: 3,
  categoriesPerRecipe: 2,
  ingredientsPerRecipe: 30,
  stepsPerRecipe: 50,
  recipesPerAuthor: 1000,
  folders: 50,
  folderNameLength: 150,
  recipesPerFolder: 100,
  favorites: 1000,
  photoMaxBytes: 10 * 1024 * 1024,
  photoTypes: ['image/jpeg', 'image/png', 'image/webp'],
  listBlock: 10,
} as const;
