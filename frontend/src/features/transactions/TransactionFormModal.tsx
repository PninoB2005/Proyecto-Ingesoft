import { useEffect, useMemo } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import { Button } from '@/components/ui/Button';
import { todayISO } from '@/lib/format';
import type { Category, MovementType, Transaction } from '@/types/api';

const schema = z.object({
  type: z.enum(['INGRESO', 'GASTO']),
  amount: z
    .string()
    .min(1, 'El valor es obligatorio.')
    .refine((v) => Number(v) > 0, 'El valor debe ser mayor que cero.'),
  category_id: z.string().min(1, 'Selecciona una categoría.'),
  transaction_date: z.string().min(1, 'La fecha es obligatoria.'),
  description: z.string().trim().optional(),
});

type FormValues = z.infer<typeof schema>;

export interface TransactionFormValues {
  type: MovementType;
  amount: string;
  category_id: number;
  transaction_date: string;
  description?: string | null;
}

interface Props {
  open: boolean;
  initial?: Transaction | null;
  /** Tipo preseleccionado al crear (ingreso/gasto rápido). */
  defaultType?: MovementType;
  categories: Category[];
  saving: boolean;
  onClose: () => void;
  onSubmit: (values: TransactionFormValues) => void;
}

export function TransactionFormModal({
  open,
  initial,
  defaultType = 'GASTO',
  categories,
  saving,
  onClose,
  onSubmit,
}: Props) {
  const isEdit = Boolean(initial);

  const {
    register,
    handleSubmit,
    watch,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      type: defaultType,
      amount: '',
      category_id: '',
      transaction_date: todayISO(),
      description: '',
    },
  });

  const selectedType = watch('type');

  // Solo categorías activas del tipo elegido (y la actual aunque esté inactiva).
  const categoryOptions = useMemo(() => {
    return categories
      .filter(
        (c) =>
          c.type === selectedType &&
          (c.is_active || c.id === initial?.category_id),
      )
      .map((c) => ({ value: c.id, label: c.name }));
  }, [categories, selectedType, initial]);

  useEffect(() => {
    if (open) {
      reset({
        type: initial?.type ?? defaultType,
        amount: initial ? String(Number(initial.amount)) : '',
        category_id: initial ? String(initial.category_id) : '',
        transaction_date: initial?.transaction_date ?? todayISO(),
        description: initial?.description ?? '',
      });
    }
  }, [open, initial, defaultType, reset]);

  const submit = (data: FormValues) => {
    onSubmit({
      type: data.type,
      amount: data.amount,
      category_id: Number(data.category_id),
      transaction_date: data.transaction_date,
      description: data.description?.trim() ? data.description.trim() : null,
    });
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEdit ? 'Editar transacción' : 'Nueva transacción'}
      description={
        isEdit
          ? 'Actualiza los datos del movimiento.'
          : 'Registra un ingreso o un gasto.'
      }
      footer={
        <>
          <Button variant="outline" onClick={onClose} disabled={saving}>
            Cancelar
          </Button>
          <Button form="tx-form" type="submit" loading={saving}>
            {isEdit ? 'Guardar cambios' : 'Registrar'}
          </Button>
        </>
      }
    >
      <form id="tx-form" onSubmit={handleSubmit(submit)} className="space-y-4">
        <Select
          label="Tipo de movimiento"
          options={[
            { value: 'GASTO', label: 'Gasto' },
            { value: 'INGRESO', label: 'Ingreso' },
          ]}
          error={errors.type?.message}
          {...register('type')}
        />
        <Input
          label="Valor (COP)"
          type="number"
          inputMode="numeric"
          min={0}
          step="1"
          placeholder="Ej. 150000"
          error={errors.amount?.message}
          {...register('amount')}
        />
        <Select
          label="Categoría"
          placeholder={
            categoryOptions.length ? 'Selecciona una categoría' : 'No hay categorías de este tipo'
          }
          options={categoryOptions}
          required
          error={errors.category_id?.message}
          {...register('category_id')}
        />
        <Input
          label="Fecha"
          type="date"
          error={errors.transaction_date?.message}
          {...register('transaction_date')}
        />
        <Textarea
          label="Descripción (opcional)"
          placeholder="Ej. Almuerzo con el equipo"
          {...register('description')}
        />
      </form>
    </Modal>
  );
}
