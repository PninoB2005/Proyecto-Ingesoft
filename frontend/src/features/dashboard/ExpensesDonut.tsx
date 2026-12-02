import { useMemo } from 'react';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { PieChart as PieIcon } from 'lucide-react';
import { useTheme } from '@/context/ThemeContext';
import { chartPalette } from '@/lib/chartColors';
import { formatCOP, toNumber } from '@/lib/format';
import { EmptyState } from '@/components/ui/EmptyState';
import { ChartTooltip } from './ChartTooltip';
import type { CategoryExpense } from '@/types/api';

export function ExpensesDonut({ data }: { data: CategoryExpense[] }) {
  const { resolved } = useTheme();
  const palette = chartPalette(resolved === 'dark');

  const chartData = useMemo(
    () =>
      data
        .map((d) => ({
          name: d.name,
          value: toNumber(d.total),
          percentage: toNumber(d.percentage),
        }))
        .filter((d) => d.value > 0),
    [data],
  );

  const total = chartData.reduce((acc, d) => acc + d.value, 0);

  if (chartData.length === 0) {
    return (
      <EmptyState
        icon={PieIcon}
        title="Sin gastos en este período"
        description="Registra gastos para ver cómo se distribuyen por categoría."
      />
    );
  }

  return (
    <div className="flex flex-col items-center gap-4 lg:flex-row">
      <div className="relative h-56 w-full max-w-[240px]">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={chartData}
              dataKey="value"
              nameKey="name"
              innerRadius="62%"
              outerRadius="100%"
              paddingAngle={2}
              stroke="none"
            >
              {chartData.map((_, i) => (
                <Cell key={i} fill={palette[i % palette.length]} />
              ))}
            </Pie>
            <Tooltip content={<ChartTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-text-muted">Total</span>
          <span className="text-sm font-semibold text-text">{formatCOP(total)}</span>
        </div>
      </div>

      {/* Leyenda con valores y porcentajes */}
      <ul className="flex-1 space-y-2 self-stretch">
        {chartData.map((d, i) => (
          <li key={d.name} className="flex items-center gap-2.5 text-sm">
            <span
              className="h-2.5 w-2.5 shrink-0 rounded-full"
              style={{ backgroundColor: palette[i % palette.length] }}
            />
            <span className="min-w-0 flex-1 truncate text-text-muted">{d.name}</span>
            <span className="font-medium text-text">{formatCOP(d.value)}</span>
            <span className="w-11 text-right text-xs text-text-muted">
              {d.percentage.toFixed(1)}%
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
