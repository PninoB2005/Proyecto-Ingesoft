import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  User as UserIcon,
  Mail,
  ShieldCheck,
  LogOut,
  Monitor,
  Sun,
  Moon,
  CalendarDays,
  KeyRound,
} from 'lucide-react';
import { Card, CardHeader } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { PasswordInput } from '@/components/ui/PasswordInput';
import { useAuth } from '@/context/AuthContext';
import { useTheme, type ThemePreference } from '@/context/ThemeContext';
import { useToast } from '@/context/ToastContext';
import { authService } from '@/services/authService';
import { toApiError } from '@/lib/apiError';
import { formatDate } from '@/lib/format';
import { cn } from '@/lib/cn';
import { UsersList } from '@/features/admin/UsersList';

const THEME_OPTIONS: { value: ThemePreference; label: string; icon: typeof Sun }[] = [
  { value: 'light', label: 'Claro', icon: Sun },
  { value: 'dark', label: 'Oscuro', icon: Moon },
  { value: 'system', label: 'Sistema', icon: Monitor },
];

const profileSchema = z.object({
  name: z
    .string()
    .trim()
    .min(1, 'El nombre es obligatorio.')
    .max(100, 'El nombre no puede superar 100 caracteres.'),
  email: z
    .string()
    .min(1, 'El correo es obligatorio.')
    .email('Introduce un correo electrónico válido.'),
});
type ProfileForm = z.infer<typeof profileSchema>;

const passwordSchema = z
  .object({
    current_password: z.string().min(1, 'Ingresa tu contraseña actual.'),
    new_password: z
      .string()
      .min(8, 'La nueva contraseña debe tener al menos 8 caracteres.')
      .max(128, 'La contraseña no puede superar 128 caracteres.'),
    confirm_password: z.string().min(1, 'Confirma la nueva contraseña.'),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    path: ['confirm_password'],
    message: 'Las contraseñas no coinciden.',
  });
type PasswordForm = z.infer<typeof passwordSchema>;

export default function SettingsPage() {
  const { user, isAdmin, logout, refreshUser } = useAuth();
  const { preference, setPreference } = useTheme();
  const toast = useToast();

  const profileForm = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    values: { name: user?.name ?? '', email: user?.email ?? '' },
  });

  const passwordForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: '', new_password: '', confirm_password: '' },
  });

  const [pwError, setPwError] = useState<string | null>(null);

  if (!user) return null;

  const onSaveProfile = async (data: ProfileForm) => {
    try {
      // Solo enviamos lo que cambió para no tocar campos sin necesidad.
      const payload: { name?: string; email?: string } = {};
      if (data.name.trim() !== user.name) payload.name = data.name.trim();
      if (data.email !== user.email) payload.email = data.email;
      if (Object.keys(payload).length === 0) {
        toast.info('No hay cambios que guardar.');
        return;
      }
      await authService.updateProfile(payload);
      await refreshUser();
      toast.success('Perfil actualizado.');
    } catch (e) {
      const err = toApiError(e);
      toast.error(
        err.code === 'CONFLICT'
          ? 'Ya existe una cuenta con ese correo electrónico.'
          : err.details[0]?.message ?? err.message,
      );
    }
  };

  const onChangePassword = async (data: PasswordForm) => {
    setPwError(null);
    try {
      await authService.changePassword({
        current_password: data.current_password,
        new_password: data.new_password,
      });
      passwordForm.reset();
      toast.success('Contraseña actualizada.');
    } catch (e) {
      const err = toApiError(e);
      setPwError(
        err.code === 'INVALID_CREDENTIALS'
          ? 'La contraseña actual es incorrecta.'
          : err.details[0]?.message ?? err.message,
      );
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-text">Configuración</h2>
        <p className="mt-1 text-sm text-text-muted">
          Administra tu información, seguridad y apariencia.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Información personal (editable) */}
        <Card className="p-5">
          <CardHeader
            title="Información personal"
            description="Actualiza tu nombre y correo electrónico."
          />
          <form
            onSubmit={profileForm.handleSubmit(onSaveProfile)}
            className="mt-4 space-y-4"
          >
            <Input
              label="Nombre"
              leftIcon={<UserIcon size={16} />}
              error={profileForm.formState.errors.name?.message}
              {...profileForm.register('name')}
            />
            <Input
              label="Correo electrónico"
              type="email"
              leftIcon={<Mail size={16} />}
              error={profileForm.formState.errors.email?.message}
              {...profileForm.register('email')}
            />
            <div className="grid grid-cols-2 gap-3">
              <div className="flex items-center gap-2 rounded-xl border border-border bg-surface-muted/40 px-3 py-2.5 text-sm">
                <ShieldCheck size={16} className="text-accent" />
                <span className="text-text-muted">Rol:</span>
                <Badge tone={user.role === 'ADMIN' ? 'accent' : 'neutral'}>
                  {user.role === 'ADMIN' ? 'Administrador' : 'Usuario'}
                </Badge>
              </div>
              <div className="flex items-center gap-2 rounded-xl border border-border bg-surface-muted/40 px-3 py-2.5 text-sm">
                <CalendarDays size={16} className="text-accent" />
                <span className="truncate text-text-muted">
                  {formatDate(user.created_at)}
                </span>
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" loading={profileForm.formState.isSubmitting}>
                Guardar cambios
              </Button>
            </div>
          </form>
        </Card>

        <div className="space-y-6">
          {/* Seguridad: cambio de contraseña */}
          <Card className="p-5">
            <CardHeader
              title="Cambiar contraseña"
              description="Necesitas tu contraseña actual para confirmar."
            />
            <form
              onSubmit={passwordForm.handleSubmit(onChangePassword)}
              className="mt-4 space-y-4"
            >
              {pwError && (
                <div className="rounded-xl border border-danger/30 bg-danger/8 px-3.5 py-2.5 text-sm text-danger">
                  {pwError}
                </div>
              )}
              <PasswordInput
                label="Contraseña actual"
                autoComplete="current-password"
                error={passwordForm.formState.errors.current_password?.message}
                {...passwordForm.register('current_password')}
              />
              <PasswordInput
                label="Nueva contraseña"
                autoComplete="new-password"
                hint="Entre 8 y 128 caracteres."
                error={passwordForm.formState.errors.new_password?.message}
                {...passwordForm.register('new_password')}
              />
              <PasswordInput
                label="Confirmar nueva contraseña"
                autoComplete="new-password"
                error={passwordForm.formState.errors.confirm_password?.message}
                {...passwordForm.register('confirm_password')}
              />
              <div className="flex justify-end">
                <Button
                  type="submit"
                  variant="outline"
                  leftIcon={<KeyRound size={16} />}
                  loading={passwordForm.formState.isSubmitting}
                >
                  Actualizar contraseña
                </Button>
              </div>
            </form>
          </Card>

          {/* Apariencia */}
          <Card className="p-5">
            <CardHeader
              title="Apariencia"
              description="Elige el tema de la interfaz. Se aplica al instante."
            />
            <div className="mt-4 grid grid-cols-3 gap-3">
              {THEME_OPTIONS.map((opt) => {
                const Icon = opt.icon;
                const active = preference === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    onClick={() => setPreference(opt.value)}
                    className={cn(
                      'flex flex-col items-center gap-2 rounded-xl border px-3 py-4 text-sm font-medium transition-all',
                      active
                        ? 'border-accent bg-accent-soft text-accent'
                        : 'border-border bg-surface text-text-muted hover:border-accent/40 hover:text-text',
                    )}
                    aria-pressed={active}
                  >
                    <Icon size={20} />
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </Card>

          {/* Sesión */}
          <Card className="p-5">
            <CardHeader
              title="Sesión"
              description="Tu sesión usa un token JWT guardado en este navegador."
            />
            <div className="mt-4">
              <Button variant="danger" leftIcon={<LogOut size={16} />} onClick={logout}>
                Cerrar sesión
              </Button>
            </div>
          </Card>
        </div>
      </div>

      {/* Administración de usuarios (solo ADMIN, solo lectura) */}
      {isAdmin && <UsersList />}
    </div>
  );
}
