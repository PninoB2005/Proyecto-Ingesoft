import { useCallback, useEffect, useState } from 'react';
import { Users, RefreshCw } from 'lucide-react';
import { Card, CardHeader } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { Skeleton } from '@/components/ui/Skeleton';
import { userService } from '@/services/userService';
import { toApiError } from '@/lib/apiError';
import { formatDate } from '@/lib/format';
import type { User } from '@/types/api';

/** Lista de usuarios para administradores, en modo solo lectura (Req 36.2). */
export function UsersList() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setUsers(await userService.list());
    } catch (e) {
      setError(toApiError(e).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <Card className="p-5">
      <CardHeader
        title="Usuarios"
        description="Todas las cuentas registradas en Moni (solo lectura)."
        action={
          <Button
            variant="ghost"
            size="sm"
            leftIcon={<RefreshCw size={15} />}
            onClick={load}
            disabled={loading}
          >
            Actualizar
          </Button>
        }
      />

      <div className="mt-4">
        {loading ? (
          <div className="space-y-2">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-12" />
            ))}
          </div>
        ) : error ? (
          <EmptyState
            icon={Users}
            title="No se pudieron cargar los usuarios"
            description={error}
            action={<Button onClick={load}>Reintentar</Button>}
          />
        ) : users.length === 0 ? (
          <EmptyState
            icon={Users}
            title="No hay usuarios"
            description="Todavía no hay cuentas registradas."
          />
        ) : (
          <>
            {/* Tabla en escritorio */}
            <div className="hidden overflow-x-auto sm:block">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-border text-left text-xs font-medium uppercase tracking-wide text-text-muted">
                    <th className="py-2.5 pr-4">Usuario</th>
                    <th className="py-2.5 pr-4">Rol</th>
                    <th className="py-2.5 pr-4">Estado</th>
                    <th className="py-2.5">Miembro desde</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {users.map((u) => (
                    <tr key={u.id} className="text-sm">
                      <td className="py-3 pr-4">
                        <div className="flex items-center gap-3">
                          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-fg">
                            {u.name.charAt(0).toUpperCase()}
                          </span>
                          <div className="min-w-0">
                            <p className="truncate font-medium text-text">{u.name}</p>
                            <p className="truncate text-xs text-text-muted">
                              {u.email}
                            </p>
                          </div>
                        </div>
                      </td>
                      <td className="py-3 pr-4">
                        <Badge tone={u.role === 'ADMIN' ? 'accent' : 'neutral'}>
                          {u.role === 'ADMIN' ? 'Administrador' : 'Usuario'}
                        </Badge>
                      </td>
                      <td className="py-3 pr-4">
                        <Badge tone={u.is_active ? 'success' : 'danger'}>
                          {u.is_active ? 'Activo' : 'Inactivo'}
                        </Badge>
                      </td>
                      <td className="py-3 text-text-muted">
                        {formatDate(u.created_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Tarjetas en móvil */}
            <ul className="space-y-3 sm:hidden">
              {users.map((u) => (
                <li
                  key={u.id}
                  className="rounded-xl border border-border bg-surface-muted/40 p-3"
                >
                  <div className="flex items-center gap-3">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-fg">
                      {u.name.charAt(0).toUpperCase()}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-text">
                        {u.name}
                      </p>
                      <p className="truncate text-xs text-text-muted">{u.email}</p>
                    </div>
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-2">
                    <Badge tone={u.role === 'ADMIN' ? 'accent' : 'neutral'}>
                      {u.role === 'ADMIN' ? 'Administrador' : 'Usuario'}
                    </Badge>
                    <Badge tone={u.is_active ? 'success' : 'danger'}>
                      {u.is_active ? 'Activo' : 'Inactivo'}
                    </Badge>
                    <span className="text-xs text-text-muted">
                      {formatDate(u.created_at)}
                    </span>
                  </div>
                </li>
              ))}
            </ul>

            <p className="mt-3 text-xs text-text-muted">
              {users.length} usuario(s) registrado(s).
            </p>
          </>
        )}
      </div>
    </Card>
  );
}
