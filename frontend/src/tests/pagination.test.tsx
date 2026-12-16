import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { Pagination } from '@/ui/Pagination';

afterEach(cleanup);

function show(page: number, total: number, perPage = 3) {
  const change = vi.fn();
  render(<Pagination page={page} total={total} perPage={perPage} onChange={change} />);
  return change;
}

function numbers() {
  return screen.getAllByRole('button', { name: /^\d+$/ }).map(button => Number(button.textContent));
}

it.each([0, 1, 3])('hides navigation for %i items', total => {
  show(1, total);
  expect(screen.queryByRole('navigation')).toBeNull();
});

it('shows small lists without gaps', () => {
  show(2, 19);
  expect(numbers()).toEqual([1, 2, 3, 4, 5, 6, 7]);
  expect(screen.queryByText('…')).toBeNull();
});

it('offers a midpoint and the last page at the start', () => {
  const change = show(1, 120, 6);
  expect(numbers()).toEqual([1, 2, 3, 4, 5, 10, 20]);
  expect(screen.getByText('…').tagName).toBe('SPAN');
  expect(screen.getByLabelText('Назад').hasAttribute('disabled')).toBe(true);
  fireEvent.click(screen.getByText('10'));
  expect(change).toHaveBeenCalledWith(10);
});

it('keeps both ends and moves in either direction on long lists', () => {
  const change = show(167, 1001);
  expect(numbers()).toEqual([1, 166, 167, 168, 334]);
  expect(screen.getAllByText('…')).toHaveLength(2);
  expect(screen.getByRole('button', { current: 'page' }).textContent).toBe('167');
  fireEvent.click(screen.getByLabelText('Назад'));
  fireEvent.click(screen.getByLabelText('Вперёд'));
  fireEvent.click(screen.getByText('334'));
  expect(change.mock.calls).toEqual([[166], [168], [334]]);
});

it('shows the last five pages and disables forward on the final partial page', () => {
  show(334, 1001);
  expect(numbers()).toEqual([1, 167, 330, 331, 332, 333, 334]);
  expect(screen.getByLabelText('Вперёд').hasAttribute('disabled')).toBe(true);
});
