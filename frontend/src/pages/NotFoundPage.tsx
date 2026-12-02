import { useNavigate } from 'react-router-dom';
import { Compass } from 'lucide-react';
import { Logo } from '@/components/ui/Logo';
import { Button } from '@/components/ui/Button';

export default function NotFoundPage() {
  const navigate = useNavigate();
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center gap-6 bg-bg px-6 text-center">
      <Logo size={44} />
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-accent-soft text-accent">
        <Compass size={30} />
      </div>
      <div>
        <h1 className="text-3xl font-bold text-text">Página no encontrada</h1>
        <p className="mt-2 text-text-muted">
          La ruta que buscas no existe o fue movida.
        </p>
      </div>
      <Button onClick={() => navigate('/dashboard')}>Volver al inicio</Button>
    </div>
  );
}
