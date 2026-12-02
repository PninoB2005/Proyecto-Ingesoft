import { apiClient } from './apiClient';
import type { User, UserStatusPayload } from '@/types/api';

/**
 * Administración de usuarios (solo rol ADMIN, Req 36).
 *
 * Cubre las operaciones de administración del backend: listar y consultar
 * usuarios, y cambiar su Estado_Activo. La vista de Configuración usa `list`
 * para mostrar los usuarios en modo solo lectura.
 */
export const userService = {
  async list(): Promise<User[]> {
    const { data } = await apiClient.get<User[]>('/admin/users');
    return data;
  },

  async get(id: number): Promise<User> {
    const { data } = await apiClient.get<User>(`/admin/users/${id}`);
    return data;
  },

  async changeStatus(id: number, payload: UserStatusPayload): Promise<User> {
    const { data } = await apiClient.patch<User>(`/admin/users/${id}/status`, payload);
    return data;
  },
};
