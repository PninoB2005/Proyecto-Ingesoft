import { useMemo, useState } from 'react';
import {
  Plus,
  Tags,
  Pencil,
  Trash2,
  TrendingUp,
  TrendingDown,
  Lock,
} from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import {
  CategoryFormModal,
  type CategoryFormValues,
} from '@/features/categories/CategoryFormModal';
import { useCategories } from '@/hooks/useCategories';
import { categoryService } from '@/services/categoryService';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { toApiError } from '@/lib/apiError';
import type { Category } from '@/types/api';

export default function CategoriesPage() {
  const { isAdmin } = useAuth();
  const { categories, loading, error, reload } = useCategories();
  const toast = useToast();

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Category | null>(null);
  const [saving, setSaving] = useState(false);
  const [toDelete, setToDelete] = useState<Category | null>(null);
  const [deleting, setDeleting] = useState(false);

  const { income, expense } = useMemo(
    () => ({
      income: categories.filter((c) => c.type === 'INGRESO'),
      expense: categories.filter((c) => c.type === 'GASTO'),
    }),
    [categories],
  );

  const openCreate = () => {
    setEditing(null);
    setModalOpen(true);
  };
  const openEdit = (category: Category) => {
    setEditing(category);
    setModalOpen(true);
  };

  const handleSubmit = async (values: CategoryFormValues) => {
    setSaving(true);
    try {
      if (editing) {
        await categoryService.update(editing.id, {
          name: values.name,
          type: values.type,
          description: values.description,
          is_active: values.is_active,
        });
        toast.success('Categoría actualizada.');
      } else {
        await categoryService.create({
          name: values.name,
          type: values.type,
          description: values.description,
        });
        toast.success('Categoría creada.');
      }
      setModalOpen(false);
      await reload();
    } catch (e) {
      toast.error(toApiError(e).message);
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await categoryService.remove(toDelete.id);
      toast.success('Categoría eliminada.');
      setToDelete(null);
      await reload();
    } catch (e) {
      toast.error(toApiError(e).message);
    } finally {
      setDeleting(false);
    }
  };

  const renderGroup = (title: string, items: Category[], isIncome: boolean) => (
    <Card className="overflow-hidden">
      <div className="flex items-center gap-2 border-b border-border px-5 py-4">
        <span
          className={`flex h-8 w-8 items-center justify-center rounded-lg ${
            isIncome ? 'bg-success/12 text-success' : 'bg-danger/12 text-danger'
          }`}
        >
          {isIncome ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
        </span>
        <h3 className="font-semibold text-text">{title}</h3>
        <Badge tone="neutral" className="ml-auto">
          {items.length}
        </Badge>
      </div>
      {items.length === 0 ? (
        <p className="px-5 py-8 text-center text-sm text-text-muted">
          Sin categorías de este tipo.
        </p>
      ) : (
        <ul className="divide-y divide-border">
          {items.map((cat) => (
            <li
              key={cat.id}
              className="flex items-center gap-3 px-5 py-3.5 transition-colors hover:bg-surface-muted/40"
            >
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-2">
                  <span className="truncate text-sm font-medium text-text">
                    {cat.name}
                  </span>
                  {!cat.is_active && <Badge tone="neutral">Inactiva</Badge>}
                </div>
                {cat.description && (
                  <p className="truncate text-xs text-text-muted">{cat.description}</p>
                )}
              </div>
              {isAdmin && (
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    onClick={() => openEdit(cat)}
                    className="rounded-lg p-2 text-text-muted transition-colors hover:bg-surface-muted hover:text-text"
                    aria-label={`Editar ${cat.name}`}
                  >
                    <Pencil size={16} />
                  </button>
                  <button
                    type="button"
                    onClick={() => setToDelete(cat)}
                    className="rounded-lg p-2 text-text-muted transition-colors hover:bg-danger/10 hover:text-danger"
                    aria-label={`Eliminar ${cat.name}`}
                  >
                    <Trash2 size={16} />
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </Card>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-text">Categorías</h2>
          <p className="mt-1 text-sm text-text-muted">
            {isAdmin
              ? 'Administra el catálogo global de categorías.'
              : 'Consulta las categorías disponibles para tus movimientos.'}
          </p>
        </div>
        {isAdmin && (
          <Button leftIcon={<Plus size={16} />} onClick={openCreate}>
            Nueva categoría
          </Button>
        )}
      </div>

      {!isAdmin && (
        <div className="flex items-center gap-2 rounded-xl border border-border bg-surface-muted/40 px-4 py-3 text-sm text-text-muted">
          <Lock size={15} className="shrink-0" />
          <span>
            Solo los administradores pueden crear, editar o eliminar categorías.
          </span>
        </div>
      )}

      {loading ? (
        <div className="grid gap-6 md:grid-cols-2">
          <Skeleton className="h-64" />
          <Skeleton className="h-64" />
        </div>
      ) : error ? (
        <Card className="p-6">
          <EmptyState
            icon={Tags}
            title="No se pudieron cargar las categorías"
            description={error}
            action={<Button onClick={reload}>Reintentar</Button>}
          />
        </Card>
      ) : categories.length === 0 ? (
        <Card>
          <EmptyState
            icon={Tags}
            title="Todavía no hay categorías"
            description={
              isAdmin
                ? 'Crea la primera categoría para empezar a clasificar movimientos.'
                : 'Un administrador debe crear categorías.'
            }
            action={
              isAdmin ? (
                <Button leftIcon={<Plus size={16} />} onClick={openCreate}>
                  Nueva categoría
                </Button>
              ) : undefined
            }
          />
        </Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2">
          {renderGroup('Ingresos', income, true)}
          {renderGroup('Gastos', expense, false)}
        </div>
      )}

      <CategoryFormModal
        open={modalOpen}
        initial={editing}
        saving={saving}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
      />

      <ConfirmDialog
        open={toDelete !== null}
        title="Eliminar categoría"
        message={`¿Seguro que deseas eliminar "${toDelete?.name}"? Esta acción no se puede deshacer.`}
        confirmLabel="Eliminar"
        loading={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      />
    </div>
  );
}
