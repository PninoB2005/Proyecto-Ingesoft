import { Spinner } from '@/components/ui/Spinner';

export function PageLoader({ label = 'Cargando…' }: { label?: string }) {
  return (
    <div className="flex min-h-[40vh] flex-col items-center justify-center gap-3 text-text-muted">
      <Spinner size={28} className="text-accent" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function FullScreenLoader() {
  return (
    <div className="flex h-dvh items-center justify-center bg-bg">
      <Spinner size={32} className="text-accent" />
    </div>
  );
}
