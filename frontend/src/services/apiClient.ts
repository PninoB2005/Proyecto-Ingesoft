import axios, { type AxiosInstance } from 'axios';
import { tokenStorage } from '@/lib/token';
import { toApiError } from '@/lib/apiError';

const baseURL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api/v1';

export const apiClient: AxiosInstance = axios.create({
  baseURL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 20000,
});

/** Permite que el AuthContext reaccione a una sesión expirada (401). */
let onUnauthorized: (() => void) | null = null;
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  onUnauthorized = handler;
}

// Adjunta el token Bearer en cada petición si existe.
apiClient.interceptors.request.use((config) => {
  const token = tokenStorage.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Normaliza errores y gestiona sesiones expiradas de forma centralizada.
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const apiError = toApiError(error);
    const isAuthEndpoint =
      typeof error?.config?.url === 'string' &&
      error.config.url.includes('/auth/login');

    if (apiError.status === 401 && !isAuthEndpoint) {
      tokenStorage.clear();
      onUnauthorized?.();
    }
    return Promise.reject(apiError);
  },
);
