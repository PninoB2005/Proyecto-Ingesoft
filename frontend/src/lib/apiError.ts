import axios from 'axios';
import type { ApiErrorBody, ApiErrorCode } from '@/types/api';

/** Error normalizado que la UI puede mostrar de forma uniforme. */
export class ApiError extends Error {
  readonly code: ApiErrorCode | 'NETWORK_ERROR' | 'UNKNOWN';
  readonly status: number;
  readonly details: Array<{ field?: string; message: string }>;

  constructor(
    message: string,
    code: ApiError['code'],
    status: number,
    details: ApiError['details'] = [],
  ) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

/** Convierte cualquier error de Axios en un ApiError con mensaje en español. */
export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error;

  if (axios.isAxiosError(error)) {
    if (error.response) {
      const body = error.response.data as Partial<ApiErrorBody> | undefined;
      const message =
        (body && typeof body.message === 'string' && body.message) ||
        'Ocurrió un error al procesar la solicitud.';
      return new ApiError(
        message,
        (body?.code as ApiErrorCode) ?? 'UNKNOWN',
        error.response.status,
        body?.details ?? [],
      );
    }
    return new ApiError(
      'No se pudo conectar con el servidor. Verifica que el backend esté en ejecución.',
      'NETWORK_ERROR',
      0,
    );
  }

  return new ApiError('Ocurrió un error inesperado.', 'UNKNOWN', 0);
}
