import type { TooltipProps } from 'recharts';
import { formatCOP } from '@/lib/format';

/** Tooltip con estilo Moni, adaptado a claro/oscuro vía tokens del tema. */
export function ChartTooltip({ active, payload, label }: TooltipProps<number, string>) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="rounded-xl border border-border bg-surface px-3 py-2 shadow-pop">
      {label !== undefined && (
        <p className="mb-1 text-xs font-medium text-text-muted">{label}</p>
      )}
      <div className="space-y-0.5">
        {payload.map((entry, i) => (
          <div key={i} className="flex items-center gap-2 text-sm">
            <span
              className="h-2.5 w-2.5 rounded-full"
              style={{ backgroundColor: entry.color ?? entry.payload?.fill }}
            />
            <span className="text-text-muted">{entry.name}:</span>
            <span className="font-semibold text-text">
              {formatCOP(entry.value ?? 0)}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
