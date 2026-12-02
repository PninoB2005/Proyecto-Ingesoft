/**
 * Utilidades de formato con convención colombiana.
 * El backend entrega montos como cadena decimal ("150000.00"); aquí los
 * convertimos a número solo para mostrar o calcular.
 */

export function toNumber(value: string | number | null | undefined): number {
  if (value === null || value === undefined) return 0;
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) ? n : 0;
}

const copFormatter = new Intl.NumberFormat('es-CO', {
  maximumFractionDigits: 0,
  minimumFractionDigits: 0,
});

const copDecimalFormatter = new Intl.NumberFormat('es-CO', {
  maximumFractionDigits: 2,
  minimumFractionDigits: 2,
});

/**
 * Formatea un monto como pesos colombianos: `$ 150.000 COP`.
 * Por defecto redondea a enteros (los centavos rara vez aplican en COP).
 */
export function formatCOP(
  value: string | number | null | undefined,
  options?: { withDecimals?: boolean; withCurrency?: boolean },
): string {
  const n = toNumber(value);
  const withCurrency = options?.withCurrency ?? true;
  const body = options?.withDecimals
    ? copDecimalFormatter.format(n)
    : copFormatter.format(Math.round(n));
  return withCurrency ? `$ ${body} COP` : `$ ${body}`;
}

/** Variante compacta para ejes de gráficas: $ 1,2 M, $ 350 K. */
export function formatCompactCOP(value: string | number): string {
  const n = toNumber(value);
  const abs = Math.abs(n);
  if (abs >= 1_000_000) return `$ ${(n / 1_000_000).toFixed(1).replace('.', ',')}M`;
  if (abs >= 1_000) return `$ ${Math.round(n / 1_000)}K`;
  return `$ ${Math.round(n)}`;
}

const MONTHS_ES = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
  'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
];

const MONTHS_SHORT_ES = [
  'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
  'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic',
];

export function monthName(month: number): string {
  return MONTHS_ES[(month - 1 + 12) % 12] ?? '';
}

export function monthShort(month: number): string {
  return MONTHS_SHORT_ES[(month - 1 + 12) % 12] ?? '';
}

/** Convierte "YYYY-MM-DD" a fecha local sin desfase de zona horaria. */
function parseLocalDate(iso: string): Date {
  const [y, m, d] = iso.split('T')[0].split('-').map(Number);
  return new Date(y, (m ?? 1) - 1, d ?? 1);
}

/** Fecha legible: "15 de junio de 2025". */
export function formatDate(iso: string): string {
  if (!iso) return '';
  const date = parseLocalDate(iso);
  return `${date.getDate()} de ${monthName(date.getMonth() + 1)} de ${date.getFullYear()}`;
}

/** Fecha corta: "15 jun 2025". */
export function formatDateShort(iso: string): string {
  if (!iso) return '';
  const date = parseLocalDate(iso);
  return `${date.getDate()} ${monthShort(date.getMonth() + 1)} ${date.getFullYear()}`;
}

/** Devuelve la fecha de hoy en formato YYYY-MM-DD (hora local). */
export function todayISO(): string {
  const d = new Date();
  const mm = String(d.getMonth() + 1).padStart(2, '0');
  const dd = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${mm}-${dd}`;
}

/** Saludo según la hora del día. */
export function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return 'Buenos días';
  if (h < 19) return 'Buenas tardes';
  return 'Buenas noches';
}

export function fullDateToday(): string {
  const d = new Date();
  return `${d.getDate()} de ${monthName(d.getMonth() + 1)} de ${d.getFullYear()}`;
}
