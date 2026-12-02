import { type LucideIcon } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { cn } from '@/lib/cn';

type Tone = 'income' | 'expense' | 'balance' | 'budget';

const TONES: Record<Tone, { icon: string; value?: string }> = {
  income: { icon: 'bg-success/12 text-success' },
  expense: { icon: 'bg-danger/12 text-danger' },
  balance: { icon: 'bg-accent-soft text-accent' },
  budget: { icon: 'bg-warning/15 text-warning' },
};

interface StatCardProps {
  icon: LucideIcon;
  label: string;
  value: string;
  tone: Tone;
  hint?: string;
  valueClassName?: string;
}

export function StatCard({
  icon: Icon,
  label,
  value,
  tone,
  hint,
  valueClassName,
}: StatCardProps) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-text-muted">{label}</span>
        <span
          className={cn(
            'flex h-9 w-9 items-center justify-center rounded-xl',
            TONES[tone].icon,
          )}
        >
          <Icon size={18} />
        </span>
      </div>
      <p className={cn('mt-3 text-2xl font-bold tracking-tight text-text', valueClassName)}>
        {value}
      </p>
      {hint && <p className="mt-1 text-xs text-text-muted">{hint}</p>}
    </Card>
  );
}
