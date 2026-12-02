import { useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import { Button } from '@/components/ui/Button';
import type { Category } from '@/types/api';

const schema = z.object({
  name: z.string().trim().min(1, 'El nombre es obligatorio.'),
  type: z.enum(['INGRESO', 'GASTO']),
  description: z.string().trim().optional(),
  is_active: z.enum(['true', 'false']),
});

type FormValues = z.infer<typeof schema>;

export interface CategoryFormValues {
  name: string;
  type: 'INGRESO' | 'GASTO';
  description?: string | null;
  is_active: boolean;
}

interface CategoryFormModalProps {
  open: boolean;
  initial?: Category | null;
  saving: boolean;
  onClose: () => void;
  onSubmit: (values: CategoryFormValues) => void;
}

export function CategoryFormModal({
  open,
  initial,
  saving,
  onClose,
  onSubmit,
}: CategoryFormModalProps) {
  const isEdit = Boolean(initial);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', type: 'GASTO', description: '', is_active: 'true' },
  });

  useEffect(() => {
    if (open) {
      reset({
        name: initial?.name ?? '',
        type: initial?.type ?? 'GASTO',
        description: initial?.description ?? '',
        is_active: initial ? (initial.is_active ? 'true' : 'false') : 'true',
      });
    }
  }, [open, initial, reset]);

  const submit = (data: FormValues) => {
    onSubmit({
      name: data.name.trim(),
      type: data.type,
      description: data.description?.trim() ? data.description.trim() : null,
      is_active: data.is_active === 'true',
    });
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEdit ? 'Editar categoría' : 'Nueva categoría'}
      description={
        isEdit
          ? 'Actualiza los datos de la categoría.'
          : 'Crea una categoría para clasificar movimientos.'
      }
      footer={
        <>
          <Button variant="outline" onClick={onClose} disabled={saving}>
            Cancelar
          </Button>
          <Button form="category-form" type="submit" loading={saving}>
            {isEdit ? 'Guardar cambios' : 'Crear categoría'}
          </Button>
        </>
      }
    >
      <form id="category-form" onSubmit={handleSubmit(submit)} className="space-y-4">
        <Input
          label="Nombre"
          placeholder="Ej. Alimentación"
          error={errors.name?.message}
          {...register('name')}
        />
        <Select
          label="Tipo"
          options={[
            { value: 'GASTO', label: 'Gasto' },
            { value: 'INGRESO', label: 'Ingreso' },
          ]}
          error={errors.type?.message}
          {...register('type')}
        />
        <Textarea
          label="Descripción (opcional)"
          placeholder="Describe para qué se usa esta categoría"
          {...register('description')}
        />
        {isEdit && (
          <Select
            label="Estado"
            options={[
              { value: 'true', label: 'Activa' },
              { value: 'false', label: 'Inactiva' },
            ]}
            {...register('is_active')}
          />
        )}
      </form>
    </Modal>
  );
}
