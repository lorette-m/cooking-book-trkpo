import { Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from '@/layout/AppLayout';
import AuthPage from '@/pages/AuthPage';
import SearchPage from '@/pages/SearchPage';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<AuthPage mode="login" />} />
      <Route path="/register" element={<AuthPage mode="register" />} />
      <Route element={<AppLayout />}>
        <Route index element={<SearchPage />} />
        <Route path="/search" element={<SearchPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
