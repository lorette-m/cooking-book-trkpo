import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';
import { useDictionary } from '@/hooks/useDictionary';
import { useFeed, useRecipeSearch } from '@/hooks/useLists';
import { MobileDrawer } from '@/ui/MobileDrawer';
import type { RecipeSearchParams } from '@/api/types';
import { LIMITS } from '@/api/types';
import { RecipeCard, RecipeCardSkeleton } from '@/ui/RecipeCard';
import type { RecipeCard as Card } from '@/api/types';
import { FavButton } from '@/ui/FavButton';
import { Banner } from '@/ui/Banner';
import { Button } from '@/ui/Button';
import { Icon } from '@/ui/Icon';
import '@/ui/ui.css';
import './SearchPage.css';

type Filters = Omit<RecipeSearchParams, 'page' | 'per_page'>;
const NO_DIET_TAGS: number[] = [];
const nums = (values: string[]) => [...new Set(values.map(Number))].filter(
  (id) => Number.isInteger(id) && id > 0 && id <= 2_147_483_647,
);
function queryError(value = '') {
  const size = [...value.trim()].length;
  if (size && (size < LIMITS.searchMin || size > LIMITS.searchMax)) {
    return `Введите от ${LIMITS.searchMin} до ${LIMITS.searchMax} символов или очистите строку.`;
  }
  return value.includes('\0') ? 'Удалите недопустимый символ.' : '';
}
const fromParams = (sp: URLSearchParams): Filters => ({
  q: sp.get('q')?.trim() || undefined,
  ingredients: nums(sp.getAll('ingredients')),
  cuisines: nums(sp.getAll('cuisines')).slice(0, LIMITS.searchCuisines),
  diet_tags: sp.has('diet_tags') ? nums(sp.getAll('diet_tags').filter(Boolean)) : undefined, dish_categories: nums(sp.getAll('dish_categories')),
  cook_time_range_id: sp.get('cook_time_range_id') ? Number(sp.get('cook_time_range_id')) : undefined,
});
const toParams = (f: Filters) => {
  const sp = new URLSearchParams();
  if (f.q) sp.set('q', f.q); if (f.cook_time_range_id) sp.set('cook_time_range_id', String(f.cook_time_range_id));
  (['ingredients', 'cuisines', 'diet_tags', 'dish_categories'] as const).forEach((k) => f[k]?.forEach((v) => sp.append(k, String(v))));
  if (f.diet_tags?.length === 0) sp.set('diet_tags', '');
  return sp;
};
const toggle = (a: number[] = [], id: number) => (a.includes(id) ? a.filter((x) => x !== id) : [...a, id]);

function ChipGroup({ title, items, selected, onToggle, limit }: { limit?: number; title: string; items: { id: number; name: string }[]; selected: number[]; onToggle: (id: number) => void }) {
  return (
    <section><h3>{title}</h3>
      <div className="filters__chips">{items.map((i) => <button key={i.id} className="chip" aria-pressed={selected.includes(i.id)}
        disabled={limit !== undefined && selected.length >= limit && !selected.includes(i.id)}
        onClick={() => onToggle(i.id)}>{i.name}</button>)}</div>
    </section>
  );
}

function FiltersPanel({ value, profileTags, onApply, onReset, onClose }: { value: Filters; profileTags: number[]; onApply: (f: Filters) => void; onReset: () => void; onClose?: () => void }) {
  const [d, setD] = useState<Filters>(value);
  const [term, setTerm] = useState('');
  const [ingredientsOpen, setIngredientsOpen] = useState(false);
  const cuisines = useDictionary('cuisines'), times = useDictionary('cook-time-ranges'), diets = useDictionary('diet-tags'), cats = useDictionary('dish-categories'), ings = useDictionary('ingredients');
  const ingredientQuery = term.trim().toLowerCase();
  const suggestions = ings.items.filter((i) => i.name.toLowerCase().includes(ingredientQuery) && !d.ingredients?.includes(i.id));
  const ingredientLimitReached = (d.ingredients?.length ?? 0) >= LIMITS.ingredientsPerRecipe;
  const set = (p: Partial<Filters>) => setD((o) => ({ ...o, ...p }));
  return (
    <div className="filters">
      {onClose ? (
        <div style={{ display: 'grid', gridTemplateColumns: '48px 1fr auto', alignItems: 'center', gap: 8 }}>
          <Button variant="outline" className="btn--round" aria-label="Назад" onClick={onClose}><Icon name="back" /></Button>
          <h2 className="t-title" style={{ textAlign: 'center', fontSize: 18 }}>Фильтры</h2>
          <Button variant="outline" size="sm" onClick={() => { setD({ q: d.q, diet_tags: profileTags }); onReset(); }}>Сбросить</Button>
        </div>
      ) : (
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
          <h2 className="t-h3">Фильтры</h2><button className="t-caption" onClick={() => { setD({ q: d.q, diet_tags: profileTags }); onReset(); }}>Сбросить</button>
        </div>
      )}
      <ChipGroup title={`Тип кухни · до ${LIMITS.searchCuisines}`} limit={LIMITS.searchCuisines} items={cuisines.items} selected={d.cuisines ?? []} onToggle={(id) => set({ cuisines: toggle(d.cuisines, id) })} />
      <ChipGroup title="Время приготовления · один вариант" items={times.items} selected={d.cook_time_range_id ? [d.cook_time_range_id] : []}
        onToggle={(id) => set({ cook_time_range_id: d.cook_time_range_id === id ? undefined : id })} />
      <ChipGroup title="Особенности питания" items={diets.items} selected={d.diet_tags ?? []} onToggle={(id) => set({ diet_tags: toggle(d.diet_tags, id) })} />
      <ChipGroup title="Категория" items={cats.items} selected={d.dish_categories ?? []} onToggle={(id) => set({ dish_categories: toggle(d.dish_categories, id) })} />
      <section><h3>Ингредиенты</h3>
        <div
          onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setIngredientsOpen(false); }}
          onKeyDown={(e) => { if (e.key === 'Escape') setIngredientsOpen(false); }}
        >
          <div className="field"><div className="field__box">
            <input className="field__input" value={term} disabled={ingredientLimitReached} autoComplete="off"
              onChange={(e) => { setTerm(e.target.value); setIngredientsOpen(true); }}
              onFocus={() => setIngredientsOpen(true)}
              placeholder="Выберите из списка или начните вводить" aria-label="Ингредиент" />
          </div></div>
          {ingredientsOpen && !ingredientLimitReached && suggestions.length > 0 && (
            <div key={term} className="ingredient-options" tabIndex={0} aria-label="Ингредиенты">
              {suggestions.map((i) => (
                <button type="button" key={i.id} onMouseDown={(e) => e.preventDefault()} onClick={() => {
                  set({ ingredients: [...(d.ingredients ?? []), i.id] });
                  setTerm('');
                }}>{i.name}</button>
              ))}
            </div>
          )}
        </div>
        <div className="filters__chips" style={{ marginTop: 8 }}>
          {d.ingredients?.map((id) => <button key={id} className="chip" aria-pressed="true" aria-label={`Убрать ${ings.byId.get(id)}`} onClick={() => set({ ingredients: toggle(d.ingredients, id) })}>{ings.byId.get(id) ?? id}<Icon name="close" size={14} /></button>)}
        </div>
      </section>
      <div className="sheetfull__bar"><Button variant="accent" size="lg" block onClick={() => onApply(d)}>{onClose ? 'Показать рецепты' : 'Применить'}</Button></div>
    </div>
  );
}

const countActive = (f: Filters) => (f.ingredients?.length ?? 0) + (f.cuisines?.length ?? 0) + (f.diet_tags?.length ?? 0) + (f.dish_categories?.length ?? 0) + (f.cook_time_range_id ? 1 : 0);

export default function SearchPage() {
  const [sp, setSp] = useSearchParams();
  const { user, loading } = useAuth();
  const profileTags = user?.diet_tags ?? NO_DIET_TAGS;
  const urlFilters = useMemo(() => fromParams(sp), [sp]);
  const dietTags = urlFilters.diet_tags ?? profileTags;
  const filters = { ...urlFilters, diet_tags: dietTags };
  const filterKey = `${sp.toString()}:${dietTags.join(',')}`;
  const [open, setOpen] = useState(false); const [menu, setMenu] = useState(false); const [q, setQ] = useState(filters.q ?? '');
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => setQ(urlFilters.q ?? ''), [urlFilters.q]);
  const error = queryError(q);
  const invalidUrl = !!queryError(urlFilters.q);
  const active = countActive(urlFilters) > 0 || !!urlFilters.q;
  const feed = useFeed(dietTags, !active && !loading);
  const res = useRecipeSearch(filters, 10, active && !loading && !invalidUrl);
  const c = active ? res : feed;
  const pages = c.data?.pages as { items: Card[]; total?: number }[] | undefined;
  const items = pages?.flatMap((p) => p.items) ?? []; const total = active ? res.data?.pages[0]?.total ?? 0 : undefined;
  const sentinel = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = sentinel.current; if (!el || active) return;
    const io = new IntersectionObserver(([e]) => e.isIntersecting && feed.hasNextPage && !feed.isFetchingNextPage && feed.fetchNextPage(), { rootMargin: '400px' });
    io.observe(el); return () => io.disconnect();
  }, [active, feed.hasNextPage, feed.isFetchingNextPage, feed.fetchNextPage]);

  const validate = () => {
    if (!error) return true;
    setOpen(false);
    input.current?.focus();
    return false;
  };
  const apply = (f: Filters) => {
    if (!validate()) return;
    const selected = f.diet_tags ?? NO_DIET_TAGS;
    const usesProfile = selected.length === profileTags.length && selected.every((tag) => profileTags.includes(tag));
    setSp(toParams({ ...f, q: q.trim() || undefined, diet_tags: usesProfile ? undefined : selected }));
    setOpen(false);
  };
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!validate()) return;
    setSp(toParams({ ...urlFilters, q: q.trim() || undefined }));
  };
  const reset = () => setSp(toParams({ q: filters.q }));
  const n = countActive(filters);

  return (
    <div className="search">
      <aside className="only-desktop filters__panel"><FiltersPanel key={filterKey} value={filters} profileTags={profileTags} onApply={apply} onReset={reset} /></aside>
      <div>
        <div className="mhdr only-mobile">
          <Button variant="outline" className="btn--round" aria-label="Меню" onClick={() => setMenu(true)} style={{ width: 44, height: 44 }}><Icon name="menu" /></Button>
          <Link to="/" className="logo"><span className="logo__mark"><Icon name="utensils" size={22} /></span>Рецептник</Link><span />
        </div>
        <form onSubmit={submit} style={{ display: 'flex', gap: 8, marginBottom: 16 }}>
          <div className={error ? 'field field--error' : 'field'} style={{ flex: 1, minWidth: 0 }}><div className="field__box" style={{ borderRadius: 999, gap: 8, height: 52 }}>
            <Icon name="search" size={20} style={{ color: 'var(--grey)' }} />
            <input ref={input} className="field__input" value={q}
              onChange={(e) => setQ([...e.target.value].slice(0, LIMITS.searchMax).join(''))}
              placeholder="Найти рецепт…" aria-label="Поиск рецепта" aria-invalid={!!error}
              aria-describedby={error ? 'search-error' : undefined} />
            <Button type="submit" variant="ink" size="md" className="only-desktop" style={{ marginRight: -10 }}>Найти</Button></div>
            {error && <p id="search-error" className="field__error" role="alert">{error}</p>}
          </div>
          <button type="button" className="only-mobile filterbtn" aria-label={`Фильтры${n ? `, выбрано ${n}` : ''}`} onClick={() => { if (validate()) setOpen(true); }}>
            <Icon name="filters" size={22} />{n > 0 && <span className="filterbtn__badge">{n}</span>}</button>
        </form>
        {!invalidUrl && active && !c.isLoading && !c.isError && <p className="t-caption" style={{ marginBottom: 12 }}>Найдено: {total}</p>}
        {c.isError && <Banner kind="error">Не удалось загрузить рецепты. Проверьте соединение и повторите.</Banner>}
        <div className="grid grid--cards grid--3">
          {items.map((x) => <RecipeCard key={x.id} recipe={x} showHeart action={<FavButton recipeId={x.id} />} />)}
          {(c.isLoading || c.isFetchingNextPage) && Array.from({ length: 3 }, (_, i) => <RecipeCardSkeleton key={i} />)}
        </div>
        {!invalidUrl && !loading && !c.isLoading && !c.isError && items.length === 0 && <Banner kind="info">{active || dietTags.length ? 'Ничего не найдено. Измените фильтры или запрос.' : 'Пока здесь нет рецептов. Создайте первый.'}</Banner>}
        {active && res.hasNextPage && <div style={{ textAlign: 'center', marginTop: 24 }}><Button variant="outline" size="lg" onClick={() => res.fetchNextPage()} disabled={res.isFetchingNextPage}>Показать ещё</Button></div>}
        <div ref={sentinel} style={{ height: 1 }} />
      </div>
      {open && <div className="sheetfull only-mobile" role="dialog" aria-modal="true" aria-label="Фильтры"><FiltersPanel key={filterKey} value={filters} profileTags={profileTags} onApply={apply} onReset={reset} onClose={() => setOpen(false)} /></div>}
      {menu && <MobileDrawer onClose={() => setMenu(false)} />}
    </div>
  );
}
