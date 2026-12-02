import clsx, { type ClassValue } from 'clsx';

/** Une clases condicionales (envoltura fina sobre clsx). */
export function cn(...inputs: ClassValue[]): string {
  return clsx(inputs);
}
