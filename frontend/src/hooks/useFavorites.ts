import { useIsMutating, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { foldersApi } from '@/api/endpoints';
import { LIMITS } from '@/api/types';
import { useAuth } from '@/auth/AuthContext';

export function useFavorites() {
  const { user } = useAuth(); const qc = useQueryClient();
  const folders = useQuery({ queryKey: ['folders'], queryFn: foldersApi.list, enabled: !!user });
  const folderId = folders.data?.items.find((f) => f.is_default)?.id ?? null;

  const ids = useQuery({
    queryKey: ['fav-ids', folderId], enabled: !!user && folderId !== null,
    queryFn: async () => {
      const out: number[] = []; let page = 1;
      for (;;) { const r = await foldersApi.recipes(folderId!, page, 50); out.push(...r.items.map((i) => i.id)); if (page * r.per_page >= r.total) break; page++; }
      return out;
    },
  });
  const set = new Set(ids.data ?? []);

  const mutationKey = ['favorite', folderId];
  const pending = useIsMutating({ mutationKey }) > 0;
  const change = useMutation({
    mutationKey,
    mutationFn: async ({ recipeId, add }: { recipeId: number; add: boolean }) => {
      if (folderId === null) throw new Error('Папка «Избранное» недоступна.');
      if (!add) await foldersApi.removeRecipe(folderId, recipeId);
      else { if (set.size >= LIMITS.favorites) throw new Error('LIMIT'); await foldersApi.addRecipe(folderId, recipeId); }
    },
    onMutate: async ({ recipeId, add }) => {
      const key = ['fav-ids', folderId];
      await qc.cancelQueries({ queryKey: key });
      const prev = qc.getQueryData<number[]>(key);
      qc.setQueryData<number[]>(key, (ids = []) => add
        ? [...new Set([...ids, recipeId])]
        : ids.filter((id) => id !== recipeId));
      return { prev, key };
    },
    onError: (_e, _id, ctx) => ctx && qc.setQueryData(ctx.key, ctx.prev),
    onSettled: () => {
      for (const key of ['fav-ids', 'folder-ids', 'folder-recipes']) qc.invalidateQueries({ queryKey: [key] });
    },
  });
  return { isFavorite: (id: number) => set.has(id), setFavorite: change.mutate,
    pending: pending || (!!user && (folders.isLoading || ids.isLoading)), error: change.error };
}
