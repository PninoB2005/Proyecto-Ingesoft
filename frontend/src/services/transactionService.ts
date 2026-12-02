import { apiClient } from './apiClient';
import type {
  Transaction,
  TransactionFilters,
  TransactionPayload,
} from '@/types/api';

export const transactionService = {
  async list(filters?: TransactionFilters): Promise<Transaction[]> {
    const params: Record<string, string | number> = {};
    if (filters?.type) params.type = filters.type;
    if (filters?.category_id) params.category_id = filters.category_id;
    if (filters?.start_date) params.start_date = filters.start_date;
    if (filters?.end_date) params.end_date = filters.end_date;
    const { data } = await apiClient.get<Transaction[]>('/transactions', { params });
    return data;
  },

  async get(id: number): Promise<Transaction> {
    const { data } = await apiClient.get<Transaction>(`/transactions/${id}`);
    return data;
  },

  async create(payload: TransactionPayload): Promise<Transaction> {
    const { data } = await apiClient.post<Transaction>('/transactions', payload);
    return data;
  },

  async update(id: number, payload: TransactionPayload): Promise<Transaction> {
    const { data } = await apiClient.put<Transaction>(`/transactions/${id}`, payload);
    return data;
  },

  async remove(id: number): Promise<void> {
    await apiClient.delete(`/transactions/${id}`);
  },
};
