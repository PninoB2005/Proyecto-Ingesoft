import { useCallback, useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Plus,
  Search,
  ArrowLeftRight,
  Pencil,
  Trash2,
  TrendingUp,
  TrendingDown,
  X,
  ArrowDownUp,
} from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import {
  TransactionFormModal,
  type TransactionFormValues,
} from '@/features/transactions/TransactionFormModal';
import { useCategories } from '@/hooks/useCategories';
import { transactionService } from '@/services/transactionService';
import { useToast } from '@/context/ToastContext';
import { toApiError } from '@/lib/apiError';
import { formatCOP, formatDateShort, toNumber } from '@/lib/format';
import type { MovementType, Transaction, TransactionFilters } from '@/types/api';

type SortKey = 'date-desc' | 'date-asc' | 'amount-desc' | 'amount-asc';

export default function TransactionsPage() {
  const { categories, byId } = useCategories();
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filtros de servidor
  const [typeFilter, setTypeFilter] = useState<'' | MovementType>('');
  const [categoryFilter, setCategoryFilter] = useState<string>('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  // Cliente
  const [search, setSearch] = useState('');
  const [sort, setSort] = useState<SortKey>('date-desc');

  const [modalOpen, setModalOpen] = useState(false);
  const [editing, setEditing] = useState<Transaction | null>(null);
  const [defaultType, setDefaultType] = useState<MovementType>('GASTO');
  const [saving, setSaving] = useState(false);
  const [toDelete, setToDelete] = useState<Transaction | null>(null);
  const [deleting, setDeleting] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const filters: TransactionFilters = {};
      if (typeFilter) filters.type = typeFilter;
      if (categoryFilter) filters.category_id = Number(categoryFilter);
      if (startDate) filters.start_date = startDate;
      if (endDate) filters.end_date = endDate;
      const data = await transactionService.list(filters);
      setTransactions(data);
    } catch (e) {
      setError(toApiError(e).message);
    } finally {
      setLoading(false);
    }
  }, [typeFilter, categoryFilter, startDate, endDate]);

  useEffect(() => {
    void load();
  }, [load]);

  // Abre el modal automáticamente desde las acciones rápidas del dashboard.
  useEffect(() => {
    const action = searchParams.get('nuevo');
    if (action === 'ingreso' || action === 'gasto') {
      setDefaultType(action === 'ingreso' ? 'INGRESO' : 'GASTO');
      setEditing(null);
      setModalOpen(true);
      searchParams.delete('nuevo');
      setSearchParams(searchParams, { replace: true });
    }
  }, [searchParams, setSearchParams]);

  const visible = useMemo(() => {
    const term = search.trim().toLowerCase();
    let rows = transactions;
    if (term) {
      rows = rows.filter((t) => {
        const catName = byId.get(t.category_id)?.name.toLowerCase() ?? '';
        return (
          (t.description ?? '').toLowerCase().includes(term) ||
          catName.includes(term)
        );
      });
    }
    const sorted = [...rows].sort((a, b) => {
      switch (sort) {
        case 'date-asc':
          return a.transaction_date.localeCompare(b.transaction_date);
        case 'amount-desc':
          return toNumber(b.amount) - toNumber(a.amount);
        case 'amount-asc':
          return toNumber(a.amount) - toNumber(b.amount);
        case 'date-desc':
        default:
          return b.transaction_date.localeCompare(a.transaction_date);
      }
    });
    return sorted;
  }, [transactions, search, sort, byId]);

  const hasActiveFilters =
    typeFilter || categoryFilter || startDate || endDate || search;

  const clearFilters = () => {
    setTypeFilter('');
    setCategoryFilter('');
    setStartDate('');
    setEndDate('');
    setSearch('');
  };

  const openCreate = (type: MovementType) => {
    setDefaultType(type);
    setEditing(null);
    setModalOpen(true);
  };

  const handleSubmit = async (values: TransactionFormValues) => {
    setSaving(true);
    try {
      if (editing) {
        await transactionService.update(editing.id, values);
        toast.success('Transacción actualizada.');
      } else {
        await transactionService.create(values);
        toast.success('Transacción registrada.');
      }
      setModalOpen(false);
      await load();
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
      await transactionService.remove(toDelete.id);
      toast.success('Transacción eliminada.');
      setToDelete(null);
      await load();
    } catch (e) {
      toast.error(toApiError(e).message);
    } finally {
      setDeleting(false);
    }
  };

  const categoryOptions = categories.map((c) => ({ value: c.id, label: c.name }));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-text">Transacciones</h2>
          <p className="mt-1 text-sm text-text-muted">
            Registra y consulta tus ingresos y gastos.
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            leftIcon={<TrendingUp size={16} className="text-success" />}
            onClick={() => openCreate('INGRESO')}
          >
            Ingreso
          </Button>
          <Button
            leftIcon={<Plus size={16} />}
            onClick={() => openCreate('GASTO')}
          >
            Gasto
          </Button>
        </div>
      </div>

      {/* Filtros */}
      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input
            placeholder="Buscar por descripción o categoría"
            leftIcon={<Search size={16} />}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Select
            placeholder="Todos los tipos"
            options={[
              { value: 'INGRESO', label: 'Ingresos' },
              { value: 'GASTO', label: 'Gastos' },
            ]}
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value as '' | MovementType)}
          />
          <Select
            placeholder="Todas las categorías"
            options={categoryOptions}
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          />
          <Select
            options={[
              { value: 'date-desc', label: 'Más recientes' },
              { value: 'date-asc', label: 'Más antiguas' },
              { value: 'amount-desc', label: 'Mayor valor' },
              { value: 'amount-asc', label: 'Menor valor' },
            ]}
            value={sort}
            onChange={(e) => setSort(e.target.value as SortKey)}
          />
        </div>
        <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Input
            type="date"
            label="Desde"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
          <Input
            type="date"
            label="Hasta"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
          <div className="flex items-end lg:col-span-2 lg:justify-end">
            {hasActiveFilters && (
              <Button
                variant="ghost"
                size="sm"
                leftIcon={<X size={15} />}
                onClick={clearFilters}
              >
                Limpiar filtros
              </Button>
            )}
          </div>
        </div>
      </Card>

      {/* Lista */}
      {loading ? (
        <Card className="p-4">
          <div className="space-y-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <Skeleton key={i} className="h-14" />
            ))}
          </div>
        </Card>
      ) : error ? (
        <Card>
          <EmptyState
            icon={ArrowLeftRight}
            title="No se pudieron cargar las transacciones"
            description={error}
            action={<Button onClick={load}>Reintentar</Button>}
          />
        </Card>
      ) : visible.length === 0 ? (
        <Card>
          <EmptyState
            icon={ArrowLeftRight}
            title={
              hasActiveFilters
                ? 'Sin resultados'
                : '¡Todavía no tienes transacciones!'
            }
            description={
              hasActiveFilters
                ? 'Prueba a cambiar o limpiar los filtros.'
                : 'Registra tu primer movimiento para comenzar a organizar tus finanzas.'
            }
            action={
              hasActiveFilters ? (
                <Button variant="outline" onClick={clearFilters}>
                  Limpiar filtros
                </Button>
              ) : (
                <Button leftIcon={<Plus size={16} />} onClick={() => openCreate('GASTO')}>
                  Registrar movimiento
                </Button>
              )
            }
          />
        </Card>
      ) : (
        <>
          {/* Tabla en escritorio */}
          <Card className="hidden overflow-hidden md:block">
            <table className="w-full">
              <thead>
                <tr className="border-b border-border text-left text-xs font-medium uppercase tracking-wide text-text-muted">
                  <th className="px-5 py-3">Descripción</th>
                  <th className="px-5 py-3">Categoría</th>
                  <th className="px-5 py-3">Fecha</th>
                  <th className="px-5 py-3 text-right">Valor</th>
                  <th className="px-5 py-3" />
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {visible.map((tx) => (
                  <TransactionRow
                    key={tx.id}
                    tx={tx}
                    categoryName={byId.get(tx.category_id)?.name ?? 'Sin categoría'}
                    onEdit={() => {
                      setEditing(tx);
                      setModalOpen(true);
                    }}
                    onDelete={() => setToDelete(tx)}
                  />
                ))}
              </tbody>
            </table>
          </Card>

          {/* Tarjetas en móvil */}
          <div className="space-y-3 md:hidden">
            {visible.map((tx) => (
              <TransactionCard
                key={tx.id}
                tx={tx}
                categoryName={byId.get(tx.category_id)?.name ?? 'Sin categoría'}
                onEdit={() => {
                  setEditing(tx);
                  setModalOpen(true);
                }}
                onDelete={() => setToDelete(tx)}
              />
            ))}
          </div>

          <p className="flex items-center gap-1.5 text-xs text-text-muted">
            <ArrowDownUp size={13} />
            {visible.length} movimiento(s)
          </p>
        </>
      )}

      <TransactionFormModal
        open={modalOpen}
        initial={editing}
        defaultType={defaultType}
        categories={categories}
        saving={saving}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
      />

      <ConfirmDialog
        open={toDelete !== null}
        title="Eliminar transacción"
        message="¿Seguro que deseas eliminar este movimiento? Esta acción no se puede deshacer."
        confirmLabel="Eliminar"
        loading={deleting}
        onConfirm={confirmDelete}
        onCancel={() => setToDelete(null)}
      />
    </div>
  );
}

interface RowProps {
  tx: Transaction;
  categoryName: string;
  onEdit: () => void;
  onDelete: () => void;
}

function TransactionRow({ tx, categoryName, onEdit, onDelete }: RowProps) {
  const income = tx.type === 'INGRESO';
  return (
    <tr className="group text-sm transition-colors hover:bg-surface-muted/40">
      <td className="px-5 py-3.5">
        <div className="flex items-center gap-3">
          <span
            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
              income ? 'bg-success/12 text-success' : 'bg-danger/12 text-danger'
            }`}
          >
            {income ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
          </span>
          <span className="font-medium text-text">
            {tx.description || (income ? 'Ingreso' : 'Gasto')}
          </span>
        </div>
      </td>
      <td className="px-5 py-3.5 text-text-muted">{categoryName}</td>
      <td className="px-5 py-3.5 text-text-muted">
        {formatDateShort(tx.transaction_date)}
      </td>
      <td
        className={`px-5 py-3.5 text-right font-semibold ${
          income ? 'text-success' : 'text-text'
        }`}
      >
        {income ? '+' : '−'} {formatCOP(tx.amount)}
      </td>
      <td className="px-5 py-3.5">
        <div className="flex items-center justify-end gap-1 opacity-0 transition-opacity group-hover:opacity-100">
          <button
            type="button"
            onClick={onEdit}
            className="rounded-lg p-2 text-text-muted transition-colors hover:bg-surface-muted hover:text-text"
            aria-label="Editar"
          >
            <Pencil size={15} />
          </button>
          <button
            type="button"
            onClick={onDelete}
            className="rounded-lg p-2 text-text-muted transition-colors hover:bg-danger/10 hover:text-danger"
            aria-label="Eliminar"
          >
            <Trash2 size={15} />
          </button>
        </div>
      </td>
    </tr>
  );
}

function TransactionCard({ tx, categoryName, onEdit, onDelete }: RowProps) {
  const income = tx.type === 'INGRESO';
  return (
    <Card className="p-4">
      <div className="flex items-start gap-3">
        <span
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
            income ? 'bg-success/12 text-success' : 'bg-danger/12 text-danger'
          }`}
        >
          {income ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
        </span>
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium text-text">
            {tx.description || (income ? 'Ingreso' : 'Gasto')}
          </p>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-text-muted">
            <Badge tone={income ? 'income' : 'expense'}>{categoryName}</Badge>
            <span>{formatDateShort(tx.transaction_date)}</span>
          </div>
        </div>
        <span
          className={`shrink-0 text-sm font-semibold ${
            income ? 'text-success' : 'text-text'
          }`}
        >
          {income ? '+' : '−'} {formatCOP(tx.amount)}
        </span>
      </div>
      <div className="mt-3 flex justify-end gap-1 border-t border-border pt-3">
        <Button variant="ghost" size="sm" leftIcon={<Pencil size={14} />} onClick={onEdit}>
          Editar
        </Button>
        <Button
          variant="ghost"
          size="sm"
          leftIcon={<Trash2 size={14} />}
          onClick={onDelete}
          className="text-danger hover:bg-danger/10"
        >
          Eliminar
        </Button>
      </div>
    </Card>
  );
}
