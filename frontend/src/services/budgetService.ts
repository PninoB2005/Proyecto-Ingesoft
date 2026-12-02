import { apiClient } from './apiClient';
import type { Budget, BudgetPayload } from '@/types/api';

export const budgetService = {
  async list(): Promise<Budget[]> {
    const { data } = await apiClient.get<Budget[]>('/budgets');
    return data;
  },

  async get(id: number): Promise<Budget> {
    const { data } = await apiClient.get<Budget>(`/budgets/${id}`);
    return data;
  },

  async create(payload: BudgetPayload): Promise<Budget> {
    const { data } = await apiClient.post<Budget>('/budgets', payload);
    return data;
  },

  async update(id: number, payload: BudgetPayload): Promise<Budget> {
    const { data } = await apiClient.put<Budget>(`/budgets/${id}`, payload);
    return data;
  },

  async remove(id: number): Promise<void> {
    await apiClient.delete(`/budgets/${id}`);
  },
};
