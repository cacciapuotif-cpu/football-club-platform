export type ThemeColors = typeof colors

export const colors = {
  green: { 50: '#EAF3DE', 100: '#C0DD97', 200: '#97C459', 400: '#639922', 600: '#3B6D11', 700: '#316009', 800: '#27500A', 900: '#173404' },
  amber: { 50: '#FAEEDA', 300: '#F6C97A', 400: '#EF9F27', 600: '#854F0B', 800: '#633806' },
  red: { 50: '#FCEBEB', 400: '#E24B4A', 600: '#A32D2D', 800: '#791F1F' },
  gray: { 50: '#F8F7F4', 100: '#F1EFE8', 200: '#D3D1C7', 300: '#B0AEA2', 400: '#888780', 500: '#74736E', 600: '#5F5E5A', 700: '#3A3936', 800: '#292928', 900: '#1A1917' },
} as const

export const fonts = {
  display: 'Outfit',
  mono: 'FiraCode',
} as const

export const radius = { sm: 6, md: 8, lg: 12, xl: 16, pill: 20, full: 9999 } as const
export const spacing = { xs: 4, sm: 8, md: 12, lg: 16, xl: 20, xxl: 28, xxxl: 32 } as const

export const status = {
  optimal: { bg: colors.green[50], border: colors.green[100], text: colors.green[800], accent: colors.green[600] },
  caution: { bg: colors.amber[50], border: '#FAC775', text: colors.amber[800], accent: colors.amber[400] },
  danger: { bg: colors.red[50], border: '#F7C1C1', text: colors.red[800], accent: colors.red[400] },
} as const
