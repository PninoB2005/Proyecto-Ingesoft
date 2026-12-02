import { NavLink } from 'react-router-dom';
import { LogOut, PanelLeftClose, X } from 'lucide-react';
import { cn } from '@/lib/cn';
import { Logo } from '@/components/ui/Logo';
import { NAV_ITEMS } from '@/config/nav';
import { useAuth } from '@/context/AuthContext';
import { useLayout } from '@/context/LayoutContext';

interface SidebarProps {
  /** true cuando se renderiza dentro del drawer móvil. */
  mobile?: boolean;
}

export function Sidebar({ mobile = false }: SidebarProps) {
  const { user, logout } = useAuth();
  const { sidebarMode, closeMobile, cycleSidebar, isDesktop } = useLayout();

  // En móvil siempre se muestra expandido dentro del drawer.
  const collapsed = !mobile && sidebarMode === 'collapsed';

  const handleNavClick = () => {
    if (!isDesktop) closeMobile();
  };

  return (
    <aside
      className={cn(
        'flex h-full flex-col border-r border-border bg-surface',
        collapsed ? 'w-[76px]' : 'w-64',
      )}
    >
      {/* Encabezado con logo */}
      <div
        className={cn(
          'flex h-16 shrink-0 items-center border-b border-border',
          collapsed ? 'justify-center px-2' : 'justify-between px-4',
        )}
      >
        <Logo showWordmark={!collapsed} size={34} />
        {mobile ? (
          <button
            type="button"
            onClick={closeMobile}
            className="rounded-lg p-1.5 text-text-muted hover:bg-surface-muted hover:text-text"
            aria-label="Cerrar menú"
          >
            <X size={20} />
          </button>
        ) : (
          !collapsed && (
            <button
              type="button"
              onClick={cycleSidebar}
              className="rounded-lg p-1.5 text-text-muted hover:bg-surface-muted hover:text-text"
              aria-label="Contraer barra lateral"
              title="Contraer"
            >
              <PanelLeftClose size={18} />
            </button>
          )
        )}
      </div>

      {/* Navegación */}
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={handleNavClick}
              title={collapsed ? item.label : undefined}
              className={({ isActive }) =>
                cn(
                  'group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors',
                  collapsed && 'justify-center px-0',
                  isActive
                    ? 'bg-accent-soft text-accent'
                    : 'text-text-muted hover:bg-surface-muted hover:text-text',
                )
              }
            >
              <Icon size={20} className="shrink-0" />
              {!collapsed && <span className="truncate">{item.label}</span>}
            </NavLink>
          );
        })}
      </nav>

      {/* Usuario + cerrar sesión */}
      <div className="shrink-0 border-t border-border p-3">
        <div
          className={cn(
            'flex items-center gap-3 rounded-xl px-2 py-2',
            collapsed && 'justify-center px-0',
          )}
        >
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-fg">
            {user?.name?.charAt(0).toUpperCase() ?? 'U'}
          </span>
          {!collapsed && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-text">{user?.name}</p>
              <p className="truncate text-xs text-text-muted">{user?.email}</p>
            </div>
          )}
        </div>
        <button
          type="button"
          onClick={logout}
          title={collapsed ? 'Cerrar sesión' : undefined}
          className={cn(
            'mt-1 flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-text-muted transition-colors hover:bg-danger/10 hover:text-danger',
            collapsed && 'justify-center px-0',
          )}
        >
          <LogOut size={20} className="shrink-0" />
          {!collapsed && <span>Cerrar sesión</span>}
        </button>
      </div>
    </aside>
  );
}
