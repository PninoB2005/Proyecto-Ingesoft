import {
  LayoutDashboard,
  ArrowLeftRight,
  Wallet,
  Tags,
  Settings,
  type LucideIcon,
} from 'lucide-react';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  /** Si true, solo se muestra a usuarios con rol ADMIN. */
  adminOnly?: boolean;
}

export const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/transacciones', label: 'Transacciones', icon: ArrowLeftRight },
  { to: '/presupuestos', label: 'Presupuestos', icon: Wallet },
  { to: '/categorias', label: 'Categorías', icon: Tags },
  { to: '/configuracion', label: 'Configuración', icon: Settings },
];

/** Títulos y breadcrumbs por ruta para el header. */
export const ROUTE_META: Record<string, { title: string; breadcrumb: string[] }> = {
  '/dashboard': { title: 'Dashboard', breadcrumb: ['Inicio', 'Dashboard'] },
  '/transacciones': { title: 'Transacciones', breadcrumb: ['Inicio', 'Transacciones'] },
  '/presupuestos': { title: 'Presupuestos', breadcrumb: ['Inicio', 'Presupuestos'] },
  '/categorias': { title: 'Categorías', breadcrumb: ['Inicio', 'Categorías'] },
  '/configuracion': { title: 'Configuración', breadcrumb: ['Inicio', 'Configuración'] },
};
