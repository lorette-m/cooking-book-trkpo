import { useLayoutEffect } from 'react';
import { Icon } from './Icon';
import './ui.css';

export function ErrorToast({ message, onClose }: { message: string; onClose: () => void }) {
  useLayoutEffect(() => {
    const escape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', escape);
    return () => document.removeEventListener('keydown', escape);
  }, [onClose]);

  return (
    <div className="error-toast banner banner--error" role="alert">
      <span className="banner__dot"><Icon name="alert" size={16} /></span>
      <span>{message}</span>
      <button type="button" aria-label="Закрыть уведомление" onClick={onClose}>
        <Icon name="close" size={18} />
      </button>
    </div>
  );
}
