/**
 * Paleta de gráficas derivada de la identidad verde/menta de Moni.
 * Devuelve colores según el tema para que las gráficas se adapten a claro/oscuro.
 */

export const CHART_PALETTE_LIGHT = [
  '#073F32',
  '#2F8F6E',
  '#6BBF9A',
  '#B7E4C7',
  '#C9A227',
  '#B4512F',
  '#4C6A5B',
  '#8FB7A6',
];

export const CHART_PALETTE_DARK = [
  '#B7E4C7',
  '#6BBF9A',
  '#2F8F6E',
  '#9DD5AF',
  '#E9B340',
  '#F08080',
  '#8BA397',
  '#4C6A5B',
];

export function chartPalette(dark: boolean): string[] {
  return dark ? CHART_PALETTE_DARK : CHART_PALETTE_LIGHT;
}

/** Lee un token de color del tema actual como rgb(...) para Recharts. */
export function cssVar(name: string): string {
  if (typeof window === 'undefined') return '#000';
  const value = getComputedStyle(document.documentElement)
    .getPropertyValue(name)
    .trim();
  return value ? `rgb(${value.replace(/\s+/g, ' ')})` : '#000';
}
