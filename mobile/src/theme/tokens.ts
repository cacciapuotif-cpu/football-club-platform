export type ThemeColors = typeof colors

const primary = { 50: '#FFF7ED', 100: '#FFEDD5', 200: '#FED7AA', 300: '#FDBA74', 400: '#FB923C', 500: '#F97316', 600: '#EA580C', 700: '#C2410C', 800: '#9A3412', 900: '#7C2D12' } as const
const accent = { 50: '#FFFBEB', 100: '#FEF3C7', 200: '#FDE68A', 300: '#FCD34D', 400: '#FBBF24', 500: '#F59E0B', 600: '#D97706', 700: '#B45309', 800: '#92400E', 900: '#78350F' } as const
const neutral = { 0: '#FFFFFF', 50: '#FAFAF9', 100: '#F5F5F4', 150: '#EFEDE8', 200: '#E7E5E0', 300: '#D6D3CC', 400: '#A8A29A', 500: '#78716C', 600: '#57534E', 700: '#44403C', 800: '#292524', 900: '#1C1917' } as const
const riskLow = { 50: '#ECFDF5', 100: '#D1FAE5', 200: '#A7F3D0', 300: '#6EE7B7', 400: '#34D399', 500: '#10B981', 600: '#059669', 700: '#047857', 800: '#065F46', 900: '#064E3B' } as const
const riskModerate = { 50: '#FFFBEB', 100: '#FEF3C7', 300: '#FCD34D', 400: '#FBBF24', 500: '#F59E0B', 600: '#D97706', 700: '#B45309', 800: '#92400E' } as const
const riskHigh = { 50: '#FEF2F2', 100: '#FEE2E2', 300: '#FCA5A5', 400: '#F87171', 500: '#EF4444', 600: '#DC2626', 700: '#B91C1C', 800: '#991B1B' } as const
const info = { 50: '#EFF6FF', 100: '#DBEAFE', 300: '#93C5FD', 500: '#3B82F6', 600: '#2563EB', 700: '#1D4ED8', 800: '#1E40AF' } as const

export const colors = {
  primary,
  accent,
  neutral,
  risk: { low: riskLow, moderate: riskModerate, high: riskHigh },
  info,
  surface: neutral[0],
  surfaceMuted: neutral[100],
  border: neutral[300],
  text: neutral[900],
  textMuted: neutral[600],
  green: riskLow,
  amber: riskModerate,
  red: riskHigh,
  gray: neutral,
} as const

export const fonts = {
  display: 'Outfit',
  mono: 'FiraCode',
} as const

export const radius = { sm: 6, md: 8, lg: 12, xl: 16, pill: 20, full: 9999 } as const
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 20, xxl: 28, xxxl: 32 } as const

export const status = {
  optimal: { bg: colors.risk.low[50], border: colors.risk.low[100], text: colors.risk.low[800], accent: colors.risk.low[600] },
  caution: { bg: colors.risk.moderate[50], border: colors.risk.moderate[100], text: colors.risk.moderate[800], accent: colors.risk.moderate[600] },
  danger: { bg: colors.risk.high[50], border: colors.risk.high[100], text: colors.risk.high[800], accent: colors.risk.high[600] },
  info: { bg: colors.info[50], border: colors.info[100], text: colors.info[800], accent: colors.info[600] },
} as const
