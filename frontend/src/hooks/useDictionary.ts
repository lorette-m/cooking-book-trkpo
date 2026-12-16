import { useQuery } from '@tanstack/react-query';
import { dictApi, type DictName } from '@/api/endpoints';
import type { DictItem } from '@/api/types';

const indexes = new WeakMap<DictItem[], Map<number, string>>();
const empty: DictItem[] = [];

export function useDictionary(name: DictName, enabled = true) {
  const q = useQuery({
    queryKey: ['dict', name],
    queryFn: () => dictApi.get(name),
    enabled,
    staleTime: 60 * 60 * 1000,
  });
  const items = q.data?.items ?? empty;
  let byId = indexes.get(items);
  if (!byId) {
    byId = new Map(items.map((i) => [i.id, i.name]));
    indexes.set(items, byId);
  }
  return { ...q, items, byId };
}
