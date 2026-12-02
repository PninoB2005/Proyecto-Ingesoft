import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  TrendingUp,
  TrendingDown,
  Wallet,
  PiggyBank,
  Plus,
  ArrowRight,
  ArrowLeftRight,
  Target,
} from 'lucide-react';
import { Card, CardHeader } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Select } from '@/components/ui/Select';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState } from '@/components/ui/EmptyState';
import { StatCard } from '@/features/dashboard/StatCard';
import { ExpensesDonut } from '@/features/dashboard/ExpensesDonut';
import { MonthlyChart } from '@/features/dashboard/MonthlyChart';
import { dashboardService } from '@/services/dashboardService';
import { transactionService } from '@/services/transactionService';
import { useCategories } from '@/hooks/useCategories';
import { useAuth } from '@/context/AuthContext';
import { toApiError } from '@/lib/apiError';
import {
  formatCOP,
  fullDateToday,
  greeting,
  monthName,
  formatDateShort,
  toNumber,
} from '@/lib/format';
import type {
  BudgetStatusItem,
  CategoryExpense,
  MonthlySummary,
  Summary,
  Transaction,
} from '@/types/api';

const now = new Date();

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { byId } = useCategories();

  const [month, setMonth] = useState(now.getMonth() + 1);
  const [year, setYear] = useState(now.getFullYear());

  const [summary, setSummary] = useState<Summary | null>(null);
  const [expenses, setExpenses] = useState<CategoryExpense[]>([]);
  const [monthly, setMonthly] = useState<MonthlySummary[]>([]);
  const [budgetStatus, setBudgetStatus] = useState<BudgetStatusItem[]>([]);
  const [recent, setRecent] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sum, exp, mon, bud, txs] = await Promise.all([
        dashboardService.summary({ month, year }),
        dashboardService.expensesByCategory({ month, year }),
        dashboardService.monthlySummary({ year }),
        dashboardService.budgetStatus({ month, year }),
        transactionService.list(),
      ]);
      setSummary(sum);
      setExpenses(exp);
      setMonthly(mon);
      setBudgetStatus(bud);
      setRecent(
        [...txs]
          .sort((a, b) => b.transaction_date.localeCompare(a.transaction_date))
          .slice(0, 5),
      );
    } catch (e) {
      setError(toApiError(e).message);
    } finally {
      setLoading(false);
    }
  }, [month, year]);

  useEffect(() => {
    void load();
  }, [load]);

  const monthOptions = Array.from({ length: 12 }, (_, i) => ({
    value: i + 1,
    label: monthName(i + 1).replace(/^./, (s) => s.toUpperCase()),
  }));
  const yearOptions = Array.from({ length: 5 }, (_, i) => {
    const y = now.getFullYear() - 2 + i;
    return { value: y, label: String(y) };
  });

  const balanceValue = toNumber(summary?.balance);

  return (
    <div className="space-y-6">
      {/* Encabezado */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-2xl font-bold tracking-tight text-text">
            {greeting()}, {user?.name?.split(' ')[0]} 👋
          </h2>
          <p className="mt-1 text-sm text-text-muted">
            {fullDateToday()} · Este es el resumen de tus finanzas.
          </p>
        </div>
        <div className="flex gap-2">
          <Select
            options={monthOptions}
            value={month}
            onChange={(e) => setMonth(Number(e.target.value))}
            className="min-w-[8rem]"
          />
          <Select
            options={yearOptions}
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
          />
        </div>
      </div>

      {error ? (
        <Card>
          <EmptyState
            icon={Wallet}
            title="No se pudo cargar el dashboard"
            description={error}
            action={<Button onClick={load}>Reintentar</Button>}
          />
        </Card>
      ) : (
        <>
          {/* Tarjetas de resumen */}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {loading || !summary ? (
              Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-[116px]" />
              ))
            ) : (
              <>
                <StatCard
                  icon={TrendingUp}
                  label="Ingresos"
                  value={formatCOP(summary.income)}
                  tone="income"
                  hint={`${monthName(summary.month)} ${summary.year}`}
                />
                <StatCard
                  icon={TrendingDown}
                  label="Gastos"
                  value={formatCOP(summary.expense)}
                  tone="expense"
                  hint={`${monthName(summary.month)} ${summary.year}`}
                />
                <StatCard
                  icon={Wallet}
                  label="Balance"
                  value={formatCOP(summary.balance)}
                  tone="balance"
                  valueClassName={balanceValue < 0 ? 'text-danger' : 'text-text'}
                  hint={balanceValue < 0 ? 'Gastaste más de lo que ingresó' : 'Disponible este mes'}
                />
                <StatCard
                  icon={PiggyBank}
                  label="Presupuestos activos"
                  value={String(budgetStatus.length)}
                  tone="budget"
                  hint={
                    budgetStatus.filter((b) => b.status === 'EXCEEDED').length > 0
                      ? `${budgetStatus.filter((b) => b.status === 'EXCEEDED').length} excedido(s)`
                      : 'Dentro del límite'
                  }
                />
              </>
            )}
          </div>

          {/* Acciones rápidas */}
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <QuickAction
              icon={TrendingUp}
              label="Registrar ingreso"
              tone="income"
              onClick={() => navigate('/transacciones?nuevo=ingreso')}
            />
            <QuickAction
              icon={TrendingDown}
              label="Registrar gasto"
              tone="expense"
              onClick={() => navigate('/transacciones?nuevo=gasto')}
            />
            <QuickAction
              icon={Wallet}
              label="Crear presupuesto"
              tone="budget"
              onClick={() => navigate('/presupuestos')}
            />
            <QuickAction
              icon={ArrowLeftRight}
              label="Ver transacciones"
              tone="balance"
              onClick={() => navigate('/transacciones')}
            />
          </div>

          {/* Gráficas */}
          <div className="grid gap-5 lg:grid-cols-5">
            <Card className="p-5 lg:col-span-2">
              <CardHeader
                title="Gastos por categoría"
                description={`${monthName(month)} ${year}`}
              />
              <div className="mt-4">
                {loading ? <Skeleton className="h-56" /> : <ExpensesDonut data={expenses} />}
              </div>
            </Card>

            <Card className="p-5 lg:col-span-3">
              <CardHeader title="Resumen mensual" description={`Año ${year}`} />
              <div className="mt-4">
                {loading ? <Skeleton className="h-72" /> : <MonthlyChart data={monthly} />}
              </div>
            </Card>
          </div>

          {/* Estado de presupuestos + transacciones recientes */}
          <div className="grid gap-5 lg:grid-cols-5">
            <Card className="p-5 lg:col-span-2">
              <CardHeader
                title="Estado del presupuesto"
                description={`${monthName(month)} ${year}`}
                action={
                  <Link
                    to="/presupuestos"
                    className="text-sm font-medium text-accent hover:underline"
                  >
                    Ver todo
                  </Link>
                }
              />
              <div className="mt-4 space-y-4">
                {loading ? (
                  Array.from({ length: 3 }).map((_, i) => (
                    <Skeleton key={i} className="h-12" />
                  ))
                ) : budgetStatus.length === 0 ? (
                  <EmptyState
                    icon={Target}
                    title="Sin presupuestos"
                    description="Crea presupuestos para seguir tu gasto por categoría."
                    action={
                      <Button
                        size="sm"
                        leftIcon={<Plus size={14} />}
                        onClick={() => navigate('/presupuestos')}
                      >
                        Crear presupuesto
                      </Button>
                    }
                  />
                ) : (
                  budgetStatus.map((b) => {
                    const pct = toNumber(b.percentage);
                    return (
                      <div key={b.budget_id}>
                        <div className="mb-1.5 flex items-center justify-between text-sm">
                          <span className="truncate font-medium text-text">
                            {b.category_name}
                          </span>
                          <span className="shrink-0 text-xs text-text-muted">
                            {formatCOP(b.spent)} / {formatCOP(b.limit)}
                          </span>
                        </div>
                        <ProgressBar value={pct} status={b.status} />
                      </div>
                    );
                  })
                )}
              </div>
            </Card>

            <Card className="p-5 lg:col-span-3">
              <CardHeader
                title="Transacciones recientes"
                action={
                  <Link
                    to="/transacciones"
                    className="flex items-center gap-1 text-sm font-medium text-accent hover:underline"
                  >
                    Ver todas <ArrowRight size={14} />
                  </Link>
                }
              />
              <div className="mt-2">
                {loading ? (
                  <div className="space-y-2">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <Skeleton key={i} className="h-12" />
                    ))}
                  </div>
                ) : recent.length === 0 ? (
                  <EmptyState
                    icon={ArrowLeftRight}
                    title="¡Todavía no tienes transacciones!"
                    description="Registra tu primer movimiento para comenzar a organizar tus finanzas."
                    action={
                      <Button
                        size="sm"
                        leftIcon={<Plus size={14} />}
                        onClick={() => navigate('/transacciones?nuevo=gasto')}
                      >
                        Registrar movimiento
                      </Button>
                    }
                  />
                ) : (
                  <ul className="divide-y divide-border">
                    {recent.map((tx) => {
                      const income = tx.type === 'INGRESO';
                      return (
                        <li key={tx.id} className="flex items-center gap-3 py-3">
                          <span
                            className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${
                              income
                                ? 'bg-success/12 text-success'
                                : 'bg-danger/12 text-danger'
                            }`}
                          >
                            {income ? <TrendingUp size={16} /> : <TrendingDown size={16} />}
                          </span>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium text-text">
                              {tx.description || (income ? 'Ingreso' : 'Gasto')}
                            </p>
                            <div className="flex items-center gap-2 text-xs text-text-muted">
                              <Badge tone={income ? 'income' : 'expense'}>
                                {byId.get(tx.category_id)?.name ?? 'Sin categoría'}
                              </Badge>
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
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

function QuickAction({
  icon: Icon,
  label,
  tone,
  onClick,
}: {
  icon: typeof TrendingUp;
  label: string;
  tone: 'income' | 'expense' | 'budget' | 'balance';
  onClick: () => void;
}) {
  const TONES = {
    income: 'bg-success/12 text-success',
    expense: 'bg-danger/12 text-danger',
    budget: 'bg-warning/15 text-warning',
    balance: 'bg-accent-soft text-accent',
  };
  return (
    <button
      type="button"
      onClick={onClick}
      className="card flex items-center gap-3 p-4 text-left transition-all hover:-translate-y-0.5 hover:shadow-pop active:translate-y-0"
    >
      <span className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${TONES[tone]}`}>
        <Icon size={18} />
      </span>
      <span className="text-sm font-medium text-text">{label}</span>
    </button>
  );
}
