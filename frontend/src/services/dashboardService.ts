import { apiClient } from './apiClient';
import type {
  BudgetStatusItem,
  CategoryExpense,
  MonthlySummary,
  Summary,
} from '@/types/api';

interface PeriodParams {
  month?: number;
  year?: number;
}

export const dashboardService = {
  async summary(params?: PeriodParams): Promise<Summary> {
    const { data } = await apiClient.get<Summary>('/dashboard/summary', { params });
    return data;
  },

  async expensesByCategory(params?: PeriodParams): Promise<CategoryExpense[]> {
    const { data } = await apiClient.get<CategoryExpense[]>(
      '/dashboard/expenses-by-category',
      { params },
    );
    return data;
  },

  async monthlySummary(params?: { year?: number }): Promise<MonthlySummary[]> {
    const { data } = await apiClient.get<MonthlySummary[]>(
      '/dashboard/monthly-summary',
      { params },
    );
    return data;
  },

  async budgetStatus(params?: PeriodParams): Promise<BudgetStatusItem[]> {
    const { data } = await apiClient.get<BudgetStatusItem[]>(
      '/dashboard/budget-status',
      { params },
    );
    return data;
  },
};
