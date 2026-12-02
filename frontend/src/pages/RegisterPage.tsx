import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { AlertCircle, Mail, User } from 'lucide-react';
import { AuthShell } from '@/features/auth/AuthShell';
import { registerSchema, type RegisterForm } from '@/features/auth/schemas';
import { Input } from '@/components/ui/Input';
import { PasswordInput } from '@/components/ui/PasswordInput';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { toApiError } from '@/lib/apiError';

export default function RegisterPage() {
  const { register: registerUser, login } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onSubmit = async (data: RegisterForm) => {
    setServerError(null);
    try {
      await registerUser({
        name: data.name.trim(),
        email: data.email,
        password: data.password,
      });
      // El backend no inicia sesión en el registro; lo hacemos para fluidez.
      await login({ email: data.email, password: data.password });
      toast.success('¡Cuenta creada! Bienvenido a Moni.');
      navigate('/dashboard', { replace: true });
    } catch (e) {
      const err = toApiError(e);
      setServerError(
        err.code === 'CONFLICT'
          ? 'Ya existe una cuenta con ese correo electrónico.'
          : err.details[0]?.message ?? err.message,
      );
    }
  };

  return (
    <AuthShell
      title="Crea tu cuenta"
      subtitle="Empieza a organizar tus finanzas con Moni."
      footer={
        <>
          ¿Ya tienes cuenta?{' '}
          <Link to="/login" className="font-medium text-accent hover:underline">
            Inicia sesión
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        {serverError && (
          <div className="flex items-center gap-2 rounded-xl border border-danger/30 bg-danger/8 px-3.5 py-2.5 text-sm text-danger">
            <AlertCircle size={16} className="shrink-0" />
            <span>{serverError}</span>
          </div>
        )}

        <Input
          label="Nombre"
          autoComplete="name"
          placeholder="Tu nombre"
          leftIcon={<User size={16} />}
          error={errors.name?.message}
          {...register('name')}
        />

        <Input
          label="Correo electrónico"
          type="email"
          autoComplete="email"
          placeholder="tucorreo@ejemplo.com"
          leftIcon={<Mail size={16} />}
          error={errors.email?.message}
          {...register('email')}
        />

        <PasswordInput
          label="Contraseña"
          autoComplete="new-password"
          placeholder="Mínimo 8 caracteres"
          hint="Entre 8 y 128 caracteres."
          error={errors.password?.message}
          {...register('password')}
        />

        <PasswordInput
          label="Confirmar contraseña"
          autoComplete="new-password"
          placeholder="Repite tu contraseña"
          error={errors.confirmPassword?.message}
          {...register('confirmPassword')}
        />

        <Button type="submit" size="lg" loading={isSubmitting} className="w-full">
          Crear cuenta
        </Button>
      </form>
    </AuthShell>
  );
}
