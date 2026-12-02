import { cn } from '@/lib/cn';
import type { BudgetStatus } from '@/types/api';

const STATUS_BAR: Record<BudgetStatus, string> = {
  OK: 'bg-success',
  WARNING: 'bg-warning',
  EXCEEDED: 'bg-danger',
};

interface ProgressBarProps {
  /** Porcentaje 0-100+ (se recorta visualmente a 100). */
  value: number;
  status?: BudgetStatus;
  className?: string;
}

export function ProgressBar({ value, status = 'OK', className }: ProgressBarProps) {
  const width = Math.min(Math.max(value, 0), 100);
  return (
    <div
      className={cn('h-2.5 w-full overflow-hidden rounded-full bg-surface-muted', className)}
      role="progressbar"
      aria-valuenow={Math.round(value)}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div
        className={cn('h-full rounded-full transition-all duration-500', STATUS_BAR[status])}
        style={{ width: `${width}%` }}
      />
    </div>
  );
}
