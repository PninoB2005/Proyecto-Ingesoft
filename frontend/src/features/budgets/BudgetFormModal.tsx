import { useEffect, useMemo } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Modal } from '@/components/ui/Modal';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Button } from '@/components/ui/Button';
import { monthName } from '@/lib/format';
import type { Budget, Category } from '@/types/api';

const schema = z.object({
  category_id: z.string().min(1, 'Selecciona una categoría.'),
  limit: z
    .string()
    .min(1, 'El monto es obligatorio.')
    .refine((v) => Number(v) > 0, 'El monto debe ser mayor que cero.'),
  month: z.string().min(1),
  year: z.string().min(1),
});

type FormValues = z.infer<typeof schema>;

export interface BudgetFormValues {
  category_id: number;
  limit: string;
  month: number;
  year: number;
}

interface Props {
  open: boolean;
  initial?: Budget | null;
  categories: Category[];
  saving: boolean;
  onClose: () => void;
  onSubmit: (values: BudgetFormValues) => void;
}

const now = new Date();

export function BudgetFormModal({
  open,
  initial,
  categories,
  saving,
  onClose,
  onSubmit,
}: Props) {
  const isEdit = Boolean(initial);

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      category_id: '',
      limit: '',
      month: String(now.getMonth() + 1),
      year: String(now.getFullYear()),
    },
  });

  // Los presupuestos se asignan por categoría de gasto.
  const categoryOptions = useMemo(
    () =>
      categories
        .filter((c) => c.type === 'GASTO' && (c.is_active || c.id === initial?.category_id))
        .map((c) => ({ value: c.id, label: c.name })),
    [categories, initial],
  );

  const monthOptions = Array.from({ length: 12 }, (_, i) => ({
    value: i + 1,
    label: monthName(i + 1).replace(/^./, (s) => s.toUpperCase()),
  }));

  const yearOptions = Array.from({ length: 7 }, (_, i) => {
    const y = now.getFullYear() - 1 + i;
    return { value: y, label: String(y) };
  });

  useEffect(() => {
    if (open) {
      reset({
        category_id: initial ? String(initial.category_id) : '',
        limit: initial ? String(Number(initial.limit)) : '',
        month: String(initial?.month ?? now.getMonth() + 1),
        year: String(initial?.year ?? now.getFullYear()),
      });
    }
  }, [open, initial, reset]);

  const submit = (data: FormValues) => {
    onSubmit({
      category_id: Number(data.category_id),
      limit: data.limit,
      month: Number(data.month),
      year: Number(data.year),
    });
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={isEdit ? 'Editar presupuesto' : 'Nuevo presupuesto'}
      description="Define un límite de gasto mensual por categoría."
      footer={
        <>
          <Button variant="outline" onClick={onClose} disabled={saving}>
            Cancelar
          </Button>
          <Button form="budget-form" type="submit" loading={saving}>
            {isEdit ? 'Guardar cambios' : 'Crear presupuesto'}
          </Button>
        </>
      }
    >
      <form id="budget-form" onSubmit={handleSubmit(submit)} className="space-y-4">
        <Select
          label="Categoría de gasto"
          placeholder={
            categoryOptions.length
              ? 'Selecciona una categoría'
              : 'No hay categorías de gasto'
          }
          options={categoryOptions}
          required
          error={errors.category_id?.message}
          {...register('category_id')}
        />
        <Input
          label="Monto asignado (COP)"
          type="number"
          inputMode="numeric"
          min={0}
          step="1"
          placeholder="Ej. 500000"
          error={errors.limit?.message}
          {...register('limit')}
        />
        <div className="grid grid-cols-2 gap-3">
          <Select label="Mes" options={monthOptions} {...register('month')} />
          <Select label="Año" options={yearOptions} {...register('year')} />
        </div>
      </form>
    </Modal>
  );
}
