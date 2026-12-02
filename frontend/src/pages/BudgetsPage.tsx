import { useCallback, useEffect, useState } from 'react';
import { Plus, Wallet, Pencil, Trash2 } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import {
  BudgetFormModal,
  type BudgetFormValues,
} from '@/features/budgets/BudgetFormModal';
import { useCategories } from '@/hooks/useCategories';
import { budgetService } from '@/services/budgetService';
import { useToast } from '@/context/ToastContext';
import { toApiError } from '@/lib/apiError';
import { formatCOP, monthName, toNumber } from '@/lib/format';
import type { Budget, BudgetStatus } from '@/types/api';

const STATUS_META: Record<BudgetStatus, { label: string; tone: 'success' | 'warning' | 'danger' }> = {
  OK: { label: 'En control', tone: 'success' },
  WARNING: { label: 'Cerca del límite', tone: 'warning' },
  EXCEEDED: { label: 'Excedido', tone: 'danger' },
};

export default function BudgetsPage() {
  const { byId, categories } = useCategories();
  const toast = useToast();

  const [budgets, setBudgets] = useState<Budget[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Budget | null>(null);
  const [saving, setSaving] = useState(false);
  const [toDelete, setToDelete] = useState<Budget | null>(null);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await budgetService.list();
      setBudgets(data);
    } catch (e) {
      setError(toApiError(e).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSubmit = async (values: BudgetFormValues) => {
    setSaving(true);
    try {
      if (editing) {
        await budgetService.update(editing.id, values);
        toast.success('Presupuesto actualizado.');
      } else {
        await budgetService.create(values);
        toast.success('Presupuesto creado.');
      }
      setModalOpen(false);
      await load();
    } catch (e) {
      const err = toApiError(e);
      toast.error(
        err.code === 'CONFLICT'
          ? 'Ya existe un presupuesto para esa categoría y período.'
          : err.message,
      );
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!toDelete) return;
    setDeleting(true);
    try {
      await budgetService.remove(toDelete.id);
      toast.success('Presupuesto eliminado.');
      setToDelete(null);
      await load();
    } catch (e) {
      toast.error(toApiError(e).message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-text">Presupuestos</h2>
          <p className="mt-1 text-sm text-text-muted">
            Define límites de gasto mensuales y controla su consumo.
          </p>
        </div>
        <Button
          leftIcon={<Plus size={16} />}
          onClick={() => {
            setEditing(null);
            setModalOpen(true);
          }}
        >
          Nuevo presupuesto
        </Button>
      </div>

      {loading ? (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <Skeleton key={i} className="h-44" />
          ))}
        </div>
      ) : error ? (
        <Card>
          <EmptyState
            icon={Wallet}
            title="No se pudieron cargar los presupuestos"
            description={error}
            action={<Button onClick={load}>Reintentar</Button>}
          />
        </Card>
      ) : budgets.length === 0 ? (
        <Card>
          <EmptyState
            icon={Wallet}
            title="Aún no tienes presupuestos"
            description="Crea tu primer presupuesto para controlar cuánto gastas en cada categoría."
            action={
              <Button
                leftIcon={<Plus size={16} />}
                onClick={() => {
                  setEditing(null);
                  setModalOpen(true);
                }}
              >
                Nuevo presupuesto
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {budgets.map((budget) => {
            const pct = toNumber(budget.percentage);
            const limit = toNumber(budget.limit);
            const spent = toNumber(budget.spent);
            const remaining = Math.max(limit - spent, 0);
            const meta = STATUS_META[budget.status];
            const categoryName =
              byId.get(budget.category_id)?.name ?? `Categoría ${budget.category_id}`;

            return (
              <Card key={budget.id} className="group p-5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <h3 className="truncate font-semibold text-text">{categoryName}</h3>
                    <p className="text-xs text-text-muted">
                      {monthName(budget.month).replace(/^./, (s) => s.toUpperCase())}{' '}
                      {budget.year}
                    </p>
                  </div>
                  <div className="flex items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100">
                    <button
                      type="button"
                      onClick={() => {
                        setEditing(budget);
                        setModalOpen(true);
                      }}
                      className="rounded-lg p-1.5 text-text-muted transition-colors hover:bg-surface-muted hover:text-text"
                      aria-label="Editar presupuesto"
                    >
                      <Pencil size={15} />
                    </button>
                    <button
                      type="button"
                      onClick={() => setToDelete(budget)}
                      className="rounded-lg p-1.5 text-text-muted transition-colors hover:bg-danger/10 hover:text-danger"
                      aria-label="Eliminar presupuesto"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>

                <div className="mt-4 flex items-end justify-between">
                  <div>
                    <p className="text-xs text-text-muted">Gastado</p>
                    <p className="text-lg font-semibold text-text">
                      {formatCOP(budget.spent)}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-text-muted">Límite</p>
                    <p className="text-sm font-medium text-text-muted">
                      {formatCOP(budget.limit)}
                    </p>
                  </div>
                </div>

                <div className="mt-3">
                  <ProgressBar value={pct} status={budget.status} />
                  <div className="mt-2 flex items-center justify-between">
                    <Badge tone={meta.tone}>{meta.label}</Badge>
                    <span className="text-xs font-medium text-text-muted">
                      {Math.round(pct)}% ·{' '}
                      {budget.status === 'EXCEEDED'
                        ? `${formatCOP(spent - limit)} de más`
                        : `${formatCOP(remaining)} disponible`}
                    </span>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      <BudgetFormModal
        open={modalOpen}
        initial={editing}
        categories={categories}
        saving={saving}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
      />

      <ConfirmDialog
        open={toDelete !== null}
        title="Eliminar presupuesto"
        message="¿Seguro que deseas eliminar este presupuesto? Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        loading={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      />
    </div>
  );
}
