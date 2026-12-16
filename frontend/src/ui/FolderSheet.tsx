import { useLayoutEffect, useRef, useState } from 'react';
import { useMutation, useQueries, useQuery, useQueryClient } from '@tanstack/react-query';
import { foldersApi } from '@/api/endpoints';
import { ApiError } from '@/api/errors';
import { LIMITS, type Folder } from '@/api/types';
import { RemoveRecipeDialog } from './RemoveRecipeDialog';
import { BottomSheet } from './Modal';
import { Button } from './Button';
import { Banner } from './Banner';
import { Icon } from './Icon';

async function allIds(fid: number) {
  const out: number[] = []; let p = 1;
  for (;;) { const r = await foldersApi.recipes(fid, p, 50); out.push(...r.items.map((i) => i.id)); if (p * r.per_page >= r.total) return out; p++; }
}

export function FolderSheet({ recipeId, onClose }: { recipeId: number; onClose: () => void }) {
  const qc = useQueryClient();
  const [removal, setRemoval] = useState<Folder | null>(null);
  const folderList = useRef<HTMLDivElement>(null);
  const scrollPosition = useRef(0);
  // Диалог подтверждения временно заменяет список. Вернёмся к выбранной папке.
  useLayoutEffect(() => {
    if (folderList.current) folderList.current.scrollTop = scrollPosition.current;
  }, [removal]);

  function confirmRemoval(folder: Folder) {
    scrollPosition.current = folderList.current?.scrollTop ?? 0;
    setRemoval(folder);
  }
  const folders = useQuery({ queryKey: ['folders'], queryFn: foldersApi.list });
  const list = folders.data?.items ?? [];
  const members = useQueries({ queries: list.map((f) => ({ queryKey: ['folder-ids', f.id], queryFn: () => allIds(f.id) })) });
  const flip = useMutation({
    mutationFn: ({ fid, remove }: { fid: number; remove: boolean }) => remove
      ? foldersApi.removeRecipe(fid, recipeId)
      : foldersApi.addRecipe(fid, recipeId),
    onSuccess: () => Promise.all(['folder-ids', 'fav-ids', 'folder-recipes'].map(
      (key) => qc.invalidateQueries({ queryKey: [key] }),
    )),
  });
  let errorMessage = 'Не удалось изменить папку.';
  if (flip.error instanceof ApiError) {
    if (flip.error.code === 'FOLDER_RECIPES_LIMIT_EXCEEDED') errorMessage = `В папке уже ${LIMITS.recipesPerFolder} рецептов.`;
    if (flip.error.code === 'FAVORITES_LIMIT_EXCEEDED') errorMessage = `В избранном уже ${LIMITS.favorites} рецептов.`;
  }
  if (removal) return (
    <RemoveRecipeDialog folderName={removal.name} onCancel={() => setRemoval(null)}
      onConfirm={() => { flip.mutate({ fid: removal.id, remove: true }); setRemoval(null); }} />
  );
  return (
    <BottomSheet onClose={onClose}>
      <h2 className="t-h3" style={{ padding: '0 8px 4px' }}>Добавить в папки</h2>
      {flip.isError && <Banner kind="error">{errorMessage}</Banner>}
      <div className="folder-list" ref={folderList} role="group" aria-label="Список папок">
        {list.map((f, i) => {
          const has = flip.isPending && flip.variables.fid === f.id
            ? !flip.variables.remove
            : members[i]?.data?.includes(recipeId) ?? false;
          return (
            <button key={f.id} className="folder-list__item" type="button" role="checkbox"
              aria-checked={has} disabled={flip.isPending || !members[i]?.data}
              onClick={() => has ? confirmRemoval(f) : flip.mutate({ fid: f.id, remove: false })}>
              <span className="folder-list__check">{has && <Icon name="check" size={16} />}</span>
              <span>{f.name}</span>
            </button>
          );
        })}
        {!folders.isLoading && list.length === 0 && <Banner kind="info">Папок пока нет. Создайте первую на экране «Папки».</Banner>}
      </div>
      <Button variant="ink" size="lg" block onClick={onClose} style={{ marginTop: 8 }}>Готово</Button>
    </BottomSheet>
  );
}
