import { cn } from '@/lib/cn';

interface LogoProps {
  /** Muestra el nombre "Moni" junto al símbolo. */
  showWordmark?: boolean;
  /** Tamaño del símbolo en px. */
  size?: number;
  className?: string;
}

/**
 * Logo oficial de Moni, sin alterar proporciones.
 * - `moni_symbol.png`: isotipo circular (recorte del logo original).
 * - El wordmark "Moni" se compone en tipografía para adaptarse a claro/oscuro.
 */
export function Logo({ showWordmark = true, size = 36, className }: LogoProps) {
  return (
    <div className={cn('flex items-center gap-2.5', className)}>
      <img
        src="/moni_symbol.png"
        alt="Moni"
        width={size}
        height={size}
        className="shrink-0 select-none object-contain"
        style={{ width: size, height: size }}
        draggable={false}
      />
      {showWordmark && (
        <span className="text-xl font-bold tracking-tight text-text">moni</span>
      )}
    </div>
  );
}
