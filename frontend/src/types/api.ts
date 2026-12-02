/**
 * Tipos que reflejan los contratos del backend FastAPI de Moni.
 * Fuente: app/presentation/schemas/*.py y app/domain/value_objects/enums.py.
 *
 * Nota sobre dinero: el backend serializa los montos como cadena decimal
 * ("500.00") y acepta cadenas o números en la entrada. En el frontend los
 * tratamos como `string` en las respuestas y los convertimos a `number` solo
 * para cálculos o gráficas mediante utilidades de formato.
 */

export type MovementType = 'INGRESO' | 'GASTO';
export type Role = 'USER' | 'ADMIN';
export type BudgetStatus = 'OK' | 'WARNING' | 'EXCEEDED';

/** Forma de Respuesta_de_Error del backend (app/core/error_handlers.py). */
export interface ApiErrorBody {
  code: ApiErrorCode;
  message: string;
  details: Array<{ field?: string; message: string }>;
}

export type ApiErrorCode =
  | 'BUSINESS_RULE_VIOLATION'
  | 'NOT_AUTHENTICATED'
  | 'INVALID_TOKEN'
  | 'INVALID_CREDENTIALS'
  | 'INACTIVE_USER'
  | 'FORBIDDEN'
  | 'NOT_FOUND'
  | 'METHOD_NOT_ALLOWED'
  | 'CONFLICT'
  | 'VALIDATION_ERROR'
  | 'INTERNAL_ERROR';

// --- Auth / Users ---

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface User {
  id: number;
  name: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  name: string;
  email: string;
  password: string;
}

// --- Categories ---

export interface Category {
  id: number;
  name: string;
  type: MovementType;
  description: string | null;
  is_active: boolean;
}

export interface CategoryCreatePayload {
  name: string;
  type: MovementType;
  description?: string | null;
}

export interface CategoryUpdatePayload {
  name: string;
  type: MovementType;
  description?: string | null;
  is_active: boolean;
}

// --- Transactions ---

export interface Transaction {
  id: number;
  type: MovementType;
  amount: string;
  category_id: number;
  transaction_date: string; // YYYY-MM-DD
  description: string | null;
  created_at: string;
}

export interface TransactionPayload {
  type: MovementType;
  amount: string | number;
  category_id: number;
  transaction_date: string; // YYYY-MM-DD
  description?: string | null;
}

export interface TransactionFilters {
  type?: MovementType;
  category_id?: number;
  start_date?: string;
  end_date?: string;
}

// --- Budgets ---

export interface Budget {
  id: number;
  category_id: number;
  limit: string;
  month: number;
  year: number;
  spent: string;
  percentage: string;
  status: BudgetStatus;
}

export interface BudgetPayload {
  category_id: number;
  limit: string | number;
  month: number;
  year: number;
}

// --- Dashboard ---

export interface Summary {
  month: number;
  year: number;
  income: string;
  expense: string;
  balance: string;
}

export interface CategoryExpense {
  category_id: number;
  name: string;
  total: string;
  percentage: string;
}

export interface MonthlySummary {
  month: number;
  income: string;
  expense: string;
  balance: string;
}

export interface BudgetStatusItem {
  budget_id: number;
  category_id: number;
  category_name: string;
  limit: string;
  spent: string;
  percentage: string;
  status: BudgetStatus;
}

export interface UpdateProfilePayload {
  name?: string;
  email?: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

// --- Admin (ADMIN role only) ---

export interface UserStatusPayload {
  is_active: boolean;
}
