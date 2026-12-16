import type { ReactNode } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { dictApi, foldersApi } from '@/api/endpoints';
import FolderPage from '@/pages/FolderPage';
import { FavButton } from '@/ui/FavButton';
import { FolderSheet } from '@/ui/FolderSheet';
import { RecipeCard } from '@/ui/RecipeCard';

vi.mock('@/auth/AuthContext', () => ({ useAuth: () => ({ user: { id: 1 } }) }));

const recipe = {
  id: 12, author_id: 1, photo_key: null, title: 'Суп', cook_time_range_id: 1,
  servings: 2, ingredients: [1, 2], diet_tags: [1],
};
const folder = { id: 3, name: 'Избранное', user_id: 1, is_default: true };

function show(content: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, staleTime: Infinity } } });
  client.setQueryData(['folders'], { items: [folder] });
  client.setQueryData(['fav-ids', folder.id], [recipe.id]);
  client.setQueryData(['folder-ids', folder.id], [recipe.id]);
  render(
    <MemoryRouter initialEntries={['/folders/3']} future={{ v7_relativeSplatPath: true, v7_startTransition: true }}>
      <QueryClientProvider client={client}>{content}</QueryClientProvider>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
  vi.spyOn(dictApi, 'get').mockResolvedValue({ items: [] });
  vi.spyOn(foldersApi, 'recipes').mockResolvedValue({ items: [recipe], total: 1, page: 1, per_page: 6 });
  vi.spyOn(foldersApi, 'removeRecipe').mockResolvedValue(undefined);
  vi.spyOn(foldersApi, 'addRecipe').mockResolvedValue(undefined);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it('hides a confirmed removal before the server replies and restores it on failure', async () => {
  let reject!: (error: Error) => void;
  vi.mocked(foldersApi.removeRecipe).mockReturnValue(new Promise((_, fail) => { reject = fail; }));
  show(<Routes><Route path="/folders/:id" element={<FolderPage />} /></Routes>);
  fireEvent.click(await screen.findByText('Убрать из папки'));
  fireEvent.click(screen.getByText('Отмена'));
  expect(foldersApi.removeRecipe).not.toHaveBeenCalled();
  expect(screen.getByText('Суп')).toBeTruthy();
  fireEvent.click(screen.getByText('Убрать из папки'));
  fireEvent.click(screen.getByText('Убрать'));
  await waitFor(() => expect(screen.queryByText('Суп')).toBeNull());
  expect(foldersApi.removeRecipe).toHaveBeenCalledWith(3, 12);
  reject(new Error('offline'));
  expect(await screen.findByText('Суп')).toBeTruthy();
  expect(screen.getByText(/Не удалось убрать рецепт/)).toBeTruthy();
});

it.each([
  ['heart', <FavButton recipeId={12} iconOnly />, 'Убрать из избранного'],
  ['action', <FavButton recipeId={12} />, 'В избранном'],
  ['folder list', <FolderSheet recipeId={12} onClose={() => {}} />, 'Избранное'],
] as const)('asks before removing a recipe via %s', async (_, content, label) => {
  show(content);
  const trigger = () => screen.getByRole(label === 'Избранное' ? 'checkbox' : 'button', { name: label });
  fireEvent.click(trigger());
  fireEvent.keyDown(document, { key: 'Escape' });
  expect(foldersApi.removeRecipe).not.toHaveBeenCalled();
  fireEvent.click(trigger());
  fireEvent.click(screen.getByText('Убрать'));
  await waitFor(() => expect(foldersApi.removeRecipe).toHaveBeenCalledWith(3, 12));
  expect(foldersApi.removeRecipe).toHaveBeenCalledTimes(1);
  expect(foldersApi.addRecipe).not.toHaveBeenCalled();
});

it('adds favorites immediately without a removal prompt', async () => {
  show(<FavButton recipeId={99} />);
  fireEvent.click(screen.getByText('В избранное'));
  expect(screen.queryByRole('dialog')).toBeNull();
  await waitFor(() => expect(foldersApi.addRecipe).toHaveBeenCalledWith(3, 99));
});

it.each(['rcard__title', 'rcard__ingredients', 'rcard__tags'])('expands and collapses clipped %s', (field) => {
  // jsdom не выполняет вёрстку. Имитируем переполнение только одного элемента.
  vi.spyOn(Element.prototype, 'scrollHeight', 'get').mockImplementation(function (this: Element) {
    return this.classList.contains(field) ? 100 : 0;
  });
  show(<RecipeCard recipe={recipe} />);
  const toggle = screen.getByText('Показать полностью');
  const details = document.getElementById(toggle.getAttribute('aria-controls')!)!;
  expect(toggle.closest('a')).toBeNull();
  fireEvent.click(toggle);
  expect(details.classList.contains('rcard__details--expanded')).toBe(true);
  fireEvent.click(screen.getByText('Свернуть'));
  expect(toggle.getAttribute('aria-expanded')).toBe('false');
  expect(details.getAttribute('href')).toBe('/recipes/12');
});

it('omits the expand button when all content is visible', () => {
  show(<RecipeCard recipe={recipe} />);
  expect(screen.queryByText('Показать полностью')).toBeNull();
});
