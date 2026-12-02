import { useMemo } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BarChart3 } from 'lucide-react';
import { useTheme } from '@/context/ThemeContext';
import { cssVar } from '@/lib/chartColors';
import { formatCompactCOP, monthShort, toNumber } from '@/lib/format';
import { EmptyState } from '@/components/ui/EmptyState';
import { ChartTooltip } from './ChartTooltip';
import type { MonthlySummary } from '@/types/api';

export function MonthlyChart({ data }: { data: MonthlySummary[] }) {
  const { resolved } = useTheme();

  const chartData = useMemo(
    () =>
      data.map((d) => ({
        name: monthShort(d.month),
        Ingresos: toNumber(d.income),
        Gastos: toNumber(d.expense),
      })),
    [data],
  );

  const hasData = chartData.some((d) => d.Ingresos > 0 || d.Gastos > 0);

  if (!hasData) {
    return (
      <EmptyState
        icon={BarChart3}
        title="Sin movimientos este año"
        description="Cuando registres ingresos y gastos verás aquí su evolución mensual."
      />
    );
  }

  const grid = cssVar('--chart-grid');
  const axis = cssVar('--chart-axis');
  const income = resolved === 'dark' ? '#6BBF9A' : '#2F8F6E';
  const expense = resolved === 'dark' ? '#F08080' : '#B4512F';

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
          <CartesianGrid vertical={false} stroke={grid} strokeDasharray="3 3" />
          <XAxis
            dataKey="name"
            tick={{ fill: axis, fontSize: 12 }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            tick={{ fill: axis, fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            tickFormatter={(v) => formatCompactCOP(v)}
            width={64}
          />
          <Tooltip content={<ChartTooltip />} cursor={{ fill: grid, opacity: 0.3 }} />
          <Legend
            iconType="circle"
            wrapperStyle={{ fontSize: 12, color: axis, paddingTop: 8 }}
          />
          <Bar dataKey="Ingresos" fill={income} radius={[4, 4, 0, 0]} maxBarSize={28} />
          <Bar dataKey="Gastos" fill={expense} radius={[4, 4, 0, 0]} maxBarSize={28} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
