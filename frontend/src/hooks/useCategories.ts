import { useCallback, useEffect, useMemo, useState } from 'react';
import { categoryService } from '@/services/categoryService';
import { toApiError } from '@/lib/apiError';
import type { Category } from '@/types/api';

interface UseCategoriesResult {
  categories: Category[];
  loading: boolean;
  error: string | null;
  byId: Map<number, Category>;
  reload: () => Promise<void>;
}

/** Carga el catálogo de categorías compartido por transacciones y presupuestos. */
export function useCategories(): UseCategoriesResult {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await categoryService.list();
      setCategories(data);
    } catch (e) {
      setError(toApiError(e).message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  const byId = useMemo(
    () => new Map(categories.map((c) => [c.id, c])),
    [categories],
  );

  return { categories, loading, error, byId, reload };
}
