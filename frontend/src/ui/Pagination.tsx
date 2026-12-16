import { Icon } from './Icon';
import './pagination.css';

type PaginationProps = {
  page: number;
  total: number;
  perPage: number;
  onChange: (page: number) => void;
};

function visiblePages(current: number, last: number): (number | '…')[] {
  if (last <= 7) return Array.from({ length: last }, (_, i) => i + 1);

  const middle = Math.ceil(last / 2);
  if (current <= 4) {
    return middle > 6 ? [1, 2, 3, 4, 5, '…', middle, last] : [1, 2, 3, 4, 5, '…', last];
  }
  if (current >= last - 3) {
    const end = [last - 4, last - 3, last - 2, last - 1, last];
    return middle < last - 5 ? [1, middle, '…', ...end] : [1, '…', ...end];
  }
  return [1, '…', current - 1, current, current + 1, '…', last];
}

export function Pagination({ page, total, perPage, onChange }: PaginationProps) {
  const last = Math.ceil(total / perPage);
  if (last <= 1) return null;
  const current = Math.min(Math.max(page, 1), last);

  return (
    <nav aria-label="Страницы" className="pagination">
      <div className="pagination__row">
        <button type="button" aria-label="Назад" disabled={current === 1} onClick={() => onChange(current - 1)}>
          <Icon name="chevronLeft" size={18} />
        </button>
        {visiblePages(current, last).map((item, index) => item === '…' ? (
          <span key={`gap-${index}`} aria-hidden="true">…</span>
        ) : (
          <button
            key={item}
            type="button"
            className={last > 7 && item > 1 && item < last && Math.abs(item - current) > 3
              ? 'pagination__shortcut' : undefined}
            aria-current={item === current ? 'page' : undefined}
            onClick={() => onChange(item)}
          >
            {item}
          </button>
        ))}
        <button type="button" aria-label="Вперёд" disabled={current === last} onClick={() => onChange(current + 1)}>
          <Icon name="chevronRight" size={18} />
        </button>
      </div>
    </nav>
  );
}
