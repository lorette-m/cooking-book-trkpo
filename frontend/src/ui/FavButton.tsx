import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthContext';
import { useFavorites } from '@/hooks/useFavorites';
import { FAVORITES_NAME, LIMITS } from '@/api/types';
import { Button } from './Button';
import { Icon } from './Icon';
import { RemoveRecipeDialog } from './RemoveRecipeDialog';

export function FavButton({ recipeId, iconOnly }: { recipeId: number; iconOnly?: boolean }) {
  const { user } = useAuth();
  const nav = useNavigate();
  const f = useFavorites();
  const on = f.isFavorite(recipeId);
  const [confirm, setConfirm] = useState(false);

  function choose() {
    if (!user) nav('/login', { state: { from: '/' } });
    else if (on) setConfirm(true);
    else f.setFavorite({ recipeId, add: true });
  }

  return (
    <>
      {iconOnly ? (
        <button type="button" className="rcard__heart" aria-pressed={on}
          aria-label={on ? 'Убрать из избранного' : 'Добавить в избранное'}
          disabled={f.pending} onClick={choose}>
          <Icon name="heart" size={18} fill={on ? 'var(--orange)' : 'none'} stroke={on ? 'var(--orange)' : 'currentColor'} />
        </button>
      ) : (
        <Button className="fav-desk" variant={on ? 'lime' : 'outline'} size="md" disabled={f.pending}
          title={f.error?.message === 'LIMIT' ? `В избранном уже ${LIMITS.favorites} рецептов` : undefined}
          onClick={choose}>
          <Icon name={on ? 'check' : 'heart'} size={16} />{on ? 'В избранном' : 'В избранное'}
        </Button>
      )}
      {confirm && <RemoveRecipeDialog folderName={FAVORITES_NAME}
        onCancel={() => setConfirm(false)}
        onConfirm={() => { setConfirm(false); f.setFavorite({ recipeId, add: false }); }} />}
    </>
  );
}
