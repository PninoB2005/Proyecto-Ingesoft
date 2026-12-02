import { type ReactNode } from 'react';
import { Logo } from '@/components/ui/Logo';
import { ThemeToggle } from '@/components/layout/ThemeToggle';

interface AuthShellProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}

/** Marco común de las pantallas de autenticación con identidad de Moni. */
export function AuthShell({ title, subtitle, children, footer }: AuthShellProps) {
  return (
    <div className="flex min-h-dvh bg-bg">
      {/* Panel de marca (oculto en móvil) */}
      <div className="relative hidden w-1/2 flex-col justify-between overflow-hidden bg-forest p-12 text-white lg:flex">
        <div
          className="absolute inset-0 opacity-[0.12]"
          style={{
            backgroundImage:
              'radial-gradient(circle at 20% 20%, #B7E4C7 0, transparent 45%), radial-gradient(circle at 80% 70%, #B7E4C7 0, transparent 40%)',
          }}
        />
        <div className="relative z-10 flex items-center gap-2.5">
          <img
            src="/moni_symbol.png"
            alt="Moni"
            className="h-10 w-10 rounded-lg bg-white/95 p-0.5"
          />
          <span className="text-2xl font-bold tracking-tight">moni</span>
        </div>
        <div className="relative z-10 max-w-md">
          <h2 className="text-3xl font-bold leading-tight">
            Toma el control de tus finanzas personales.
          </h2>
          <p className="mt-4 text-mint">
            Registra ingresos y gastos, define presupuestos por categoría y
            entiende tu situación financiera de un vistazo.
          </p>
        </div>
        <p className="relative z-10 text-sm text-mint/70">
          © {new Date().getFullYear()} Moni. Finanzas personales.
        </p>
      </div>

      {/* Formulario */}
      <div className="flex w-full flex-col lg:w-1/2">
        <div className="flex items-center justify-between p-5">
          <div className="lg:hidden">
            <Logo size={34} />
          </div>
          <div className="ml-auto">
            <ThemeToggle />
          </div>
        </div>
        <div className="flex flex-1 items-center justify-center px-5 pb-10">
          <div className="w-full max-w-sm">
            <h1 className="text-2xl font-bold text-text">{title}</h1>
            <p className="mt-1.5 text-sm text-text-muted">{subtitle}</p>
            <div className="mt-8">{children}</div>
            <div className="mt-6 text-center text-sm text-text-muted">{footer}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
