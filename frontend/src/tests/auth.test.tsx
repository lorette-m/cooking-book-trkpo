import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import { authApi } from '@/api/endpoints';
import { ApiError } from '@/api/errors';
import { AuthProvider } from '@/auth/AuthContext';
import AuthPage from '@/pages/AuthPage';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function submit(password: string) {
  render(
    <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <QueryClientProvider client={new QueryClient()}>
        <AuthProvider><AuthPage mode="login" /></AuthProvider>
      </QueryClientProvider>
    </MemoryRouter>,
  );
  const field = screen.getByLabelText('Пароль');
  fireEvent.change(screen.getByLabelText('Логин'), { target: { value: 'cook' } });
  fireEvent.change(field, { target: { value: password } });
  fireEvent.click(screen.getByRole('button', { name: 'Войти' }));
  return field;
}

it('marks the password after rejected credentials and resets the error on input', async () => {
  vi.spyOn(authApi, 'login').mockRejectedValue(new ApiError(401, 'INVALID_CREDENTIALS'));
  const field = submit('wrong-password');
  expect((await screen.findByRole('alert')).textContent).toContain('Неверный логин или пароль');
  expect(field.closest('.field--error')).not.toBeNull();
  expect(field.getAttribute('aria-invalid')).toBe('true');
  fireEvent.change(field, { target: { value: 'changed' } });
  expect(field.getAttribute('aria-invalid')).toBe('false');
  expect(screen.queryByRole('alert')).toBeNull();
});

it('shows a password validation toast without submitting a short password', () => {
  const login = vi.spyOn(authApi, 'login');
  expect(submit('short').getAttribute('aria-invalid')).toBe('true');
  expect(screen.getByRole('alert').textContent).toContain('от 8 до 64');
  expect(login).not.toHaveBeenCalled();
});

it('does not mark credentials as invalid on a server failure', async () => {
  vi.spyOn(authApi, 'login').mockRejectedValue(new ApiError(503, null));
  const field = submit('long-password');
  await screen.findByRole('alert');
  expect(field.getAttribute('aria-invalid')).toBe('false');
});
