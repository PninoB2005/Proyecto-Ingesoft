import { Outlet } from 'react-router-dom';
import { cn } from '@/lib/cn';
import { useLayout } from '@/context/LayoutContext';
import { Sidebar } from './Sidebar';
import { Header } from './Header';

export function AppLayout() {
  const { isDesktop, sidebarMode, mobileOpen, closeMobile } = useLayout();

  const showDesktopSidebar = isDesktop && sidebarMode !== 'hidden';

  return (
    <div className="flex h-dvh overflow-hidden bg-bg">
      {/* Sidebar fijo en escritorio */}
      {showDesktopSidebar && (
        <div className="shrink-0">
          <Sidebar />
        </div>
      )}

      {/* Drawer móvil */}
      {!isDesktop && mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-forest-deep/50 backdrop-blur-sm animate-fade-in"
            onClick={closeMobile}
            aria-hidden
          />
          <div className="absolute inset-y-0 left-0 animate-slide-in-left">
            <Sidebar mobile />
          </div>
        </div>
      )}

      {/* Columna principal */}
      <div className="flex min-w-0 flex-1 flex-col">
        <Header />
        <main className={cn('flex-1 overflow-y-auto')}>
          <div className="mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 sm:py-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
