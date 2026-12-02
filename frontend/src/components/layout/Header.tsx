import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Menu, PanelLeft, ChevronRight, Settings, User as UserIcon } from 'lucide-react';
import { ROUTE_META } from '@/config/nav';
import { useLayout } from '@/context/LayoutContext';
import { useAuth } from '@/context/AuthContext';
import { ThemeToggle } from './ThemeToggle';

export function Header() {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { isDesktop, openMobile, cycleSidebar, sidebarMode, setSidebarMode } =
    useLayout();
  const { user } = useAuth();

  const meta = ROUTE_META[pathname] ?? { title: 'Moni', breadcrumb: [] };

  const handleToggle = () => {
    if (!isDesktop) {
      openMobile();
    } else if (sidebarMode === 'hidden') {
      setSidebarMode('expanded');
    } else {
      cycleSidebar();
    }
  };

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-border bg-surface/80 px-4 backdrop-blur-md sm:px-6">
      <button
        type="button"
        onClick={handleToggle}
        className="flex h-10 w-10 items-center justify-center rounded-xl text-text-muted transition-colors hover:bg-surface-muted hover:text-text"
        aria-label="Alternar barra lateral"
      >
        {isDesktop ? <PanelLeft size={20} /> : <Menu size={20} />}
      </button>

      <div className="min-w-0 flex-1">
        <h1 className="truncate text-lg font-semibold text-text">{meta.title}</h1>
        {meta.breadcrumb.length > 0 && (
          <nav className="hidden items-center gap-1 text-xs text-text-muted sm:flex">
            {meta.breadcrumb.map((crumb, i) => (
              <span key={crumb} className="flex items-center gap-1">
                {i > 0 && <ChevronRight size={12} />}
                <span className={i === meta.breadcrumb.length - 1 ? 'text-text' : ''}>
                  {crumb}
                </span>
              </span>
            ))}
          </nav>
        )}
      </div>

      <div className="flex items-center gap-2">
        <ThemeToggle />
        <button
          type="button"
          onClick={() => navigate('/configuracion')}
          className="hidden h-10 w-10 items-center justify-center rounded-xl border border-border bg-surface text-text-muted transition-colors hover:bg-surface-muted hover:text-text sm:flex"
          aria-label="Configuración"
          title="Configuración"
        >
          <Settings size={18} />
        </button>
        <Link
          to="/configuracion"
          className="flex items-center gap-2 rounded-xl border border-border bg-surface py-1.5 pl-1.5 pr-3 transition-colors hover:bg-surface-muted"
          title="Perfil"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-fg">
            {user?.name?.charAt(0).toUpperCase() ?? <UserIcon size={14} />}
          </span>
          <span className="hidden max-w-[120px] truncate text-sm font-medium text-text sm:inline">
            {user?.name}
          </span>
        </Link>
      </div>
    </header>
  );
}
