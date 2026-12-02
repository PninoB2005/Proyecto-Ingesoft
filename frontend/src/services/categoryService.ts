import { apiClient } from './apiClient';
import type {
  Category,
  CategoryCreatePayload,
  CategoryUpdatePayload,
} from '@/types/api';

export const categoryService = {
  async list(): Promise<Category[]> {
    const { data } = await apiClient.get<Category[]>('/categories');
    return data;
  },

  async get(id: number): Promise<Category> {
    const { data } = await apiClient.get<Category>(`/categories/${id}`);
    return data;
  },

  // Operaciones ADMIN (Req 31).
  async create(payload: CategoryCreatePayload): Promise<Category> {
    const { data } = await apiClient.post<Category>('/categories', payload);
    return data;
  },

  async update(id: number, payload: CategoryUpdatePayload): Promise<Category> {
    const { data } = await apiClient.put<Category>(`/categories/${id}`, payload);
    return data;
  },

  async remove(id: number): Promise<void> {
    await apiClient.delete(`/categories/${id}`);
  },
};
