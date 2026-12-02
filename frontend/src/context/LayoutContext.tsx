import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { useIsDesktop } from '@/hooks/useMediaQuery';
import { useLocalStorage } from '@/hooks/useLocalStorage';

/** Estado del sidebar en escritorio. */
export type SidebarMode = 'expanded' | 'collapsed' | 'hidden';

interface LayoutContextValue {
  isDesktop: boolean;
  /** Modo persistido para escritorio. */
  sidebarMode: SidebarMode;
  setSidebarMode: (mode: SidebarMode) => void;
  /** Alterna entre expandido/contraído (escritorio). */
  cycleSidebar: () => void;
  toggleHidden: () => void;
  /** Drawer móvil. */
  mobileOpen: boolean;
  openMobile: () => void;
  closeMobile: () => void;
}

const LayoutContext = createContext<LayoutContextValue | null>(null);

export function LayoutProvider({ children }: { children: ReactNode }) {
  const isDesktop = useIsDesktop();
  const [sidebarMode, setSidebarMode] = useLocalStorage<SidebarMode>(
    'moni.sidebar',
    'expanded',
  );
  const [mobileOpen, setMobileOpen] = useState(false);

  // Al pasar a escritorio cerramos el drawer móvil.
  useEffect(() => {
    if (isDesktop) setMobileOpen(false);
  }, [isDesktop]);

  const cycleSidebar = useCallback(() => {
    setSidebarMode(sidebarMode === 'expanded' ? 'collapsed' : 'expanded');
  }, [sidebarMode, setSidebarMode]);

  const toggleHidden = useCallback(() => {
    setSidebarMode(sidebarMode === 'hidden' ? 'expanded' : 'hidden');
  }, [sidebarMode, setSidebarMode]);

  const value = useMemo<LayoutContextValue>(
    () => ({
      isDesktop,
      sidebarMode,
      setSidebarMode,
      cycleSidebar,
      toggleHidden,
      mobileOpen,
      openMobile: () => setMobileOpen(true),
      closeMobile: () => setMobileOpen(false),
    }),
    [isDesktop, sidebarMode, setSidebarMode, cycleSidebar, toggleHidden, mobileOpen],
  );

  return <LayoutContext.Provider value={value}>{children}</LayoutContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useLayout(): LayoutContextValue {
  const ctx = useContext(LayoutContext);
  if (!ctx) throw new Error('useLayout debe usarse dentro de LayoutProvider');
  return ctx;
}
