import { ConfirmModal } from './Modal';

interface Props {
  folderName: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export function RemoveRecipeDialog({ folderName, onConfirm, onCancel }: Props) {
  return (
    <ConfirmModal
      danger
      title="Убрать рецепт из папки?"
      text={<>Рецепт исчезнет только из папки «<bdi>{folderName}</bdi>» и останется на сайте.</>}
      confirmLabel="Убрать"
      onConfirm={onConfirm}
      onCancel={onCancel}
    />
  );
}
