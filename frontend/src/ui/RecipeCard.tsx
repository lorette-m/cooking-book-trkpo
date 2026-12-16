import { useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import type { RecipeCard as Card } from '@/api/types';
import { photoUrl } from '@/api/upload';
import { useDictionary } from '@/hooks/useDictionary';
import { Icon } from './Icon';
import { FavButton } from './FavButton';
import { dishBg } from './dishColors';
import './cards.css';

interface Props { recipe: Card; action?: ReactNode; showHeart?: boolean }

export function RecipeCard({ recipe, action, showHeart }: Props) {
  const details = useRef<HTMLAnchorElement>(null);
  const detailsId = useId();
  const [expanded, setExpanded] = useState(false);
  const [clipped, setClipped] = useState(false);
  const { byId } = useDictionary('cook-time-ranges');
  const { ingredients = [], dish_categories = [], diet_tags = [], cuisine_id, meal_type_id } = recipe;
  const meals = useDictionary('meal-types', meal_type_id != null);
  const cuisines = useDictionary('cuisines', cuisine_id != null);
  const foods = useDictionary('ingredients', ingredients.length > 0);
  const categories = useDictionary('dish-categories', dish_categories.length > 0);
  const diets = useDictionary('diet-tags', diet_tags.length > 0);
  const meal = meal_type_id != null ? meals.byId.get(meal_type_id) : undefined;
  const cuisine = cuisine_id != null ? cuisines.byId.get(cuisine_id) : undefined;
  const kinds = [meal ?? 'Приём пищи не указан', cuisine ?? 'Кухня не указана'];
  const composition = ingredients.map((id) => foods.byId.get(id) ?? (foods.isLoading ? '…' : '#' + id)).join(', ');
  const src = photoUrl(recipe.photo_key);

  useLayoutEffect(() => {
    if (expanded || !details.current) return;
    const fields = Array.from(details.current.querySelectorAll('.rcard__title, .rcard__ingredients, .rcard__tags'));
    const measure = () => setClipped(fields.some((field) => field.scrollHeight > field.clientHeight));
    measure();
    const observer = new ResizeObserver(measure);
    fields.forEach((field) => observer.observe(field));
    return () => observer.disconnect();
  }, [expanded, recipe, composition, diets.byId, categories.byId]);

  return (
    <article className="rcard">
      <div className="rcard__ph">
        <Link to={`/recipes/${recipe.id}`} aria-label={recipe.title} className="rcard__photo" style={{ background: src ? 'var(--line)' : dishBg(recipe.id) }}>
          {src ? <img src={src} alt={recipe.title} loading="lazy" /> : <span className="rcard__plate" aria-hidden><i /></span>}
        </Link>
        {showHeart && <FavButton recipeId={recipe.id} iconOnly />}
      </div>
      <Link ref={details} id={detailsId} to={`/recipes/${recipe.id}`}
        className={expanded ? 'rcard__details rcard__details--expanded' : 'rcard__details'}>
        <h3 className="t-title rcard__title">{recipe.title}</h3>
        <p className="rcard__meta"><Icon name="clock" size={16} />{byId.get(recipe.cook_time_range_id) ?? '—'} · {recipe.servings} порц.</p>
        {(meal_type_id !== undefined || cuisine_id !== undefined) && (
          <p className="rcard__kind">{kinds.join(' · ')}</p>
        )}
        {recipe.ingredients !== undefined && (
          <p className="rcard__ingredients" title={composition}>
            <strong>Состав</strong> {composition || 'не указан'}
          </p>
        )}
        {(dish_categories.length > 0 || diet_tags.length > 0) && (
          <div className="rcard__tags" aria-label="Категории и особенности питания">
            {dish_categories.map((id) => (
              <span className="tag tag--lilac" key={'category-' + id}>{categories.byId.get(id) ?? '…'}</span>
            ))}
            {diet_tags.map((id) => (
              <span className="tag tag--mint" key={'diet-' + id}>{diets.byId.get(id) ?? '…'}</span>
            ))}
          </div>
        )}
      </Link>
      {(clipped || expanded) && (
        <button type="button" className="rcard__expand" aria-expanded={expanded}
          aria-controls={detailsId} onClick={() => setExpanded(!expanded)}>
          {expanded ? 'Свернуть' : 'Показать полностью'}
        </button>
      )}
      {action && <div className="rcard__action">{action}</div>}
    </article>
  );
}

export const RecipeCardSkeleton = () => <div className="skeleton" style={{ height: 300 }} />;
