import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'ng-green': {
          50: '#EAF3DE',
          100: '#C0DD97',
          200: '#97C459',
          400: '#639922',
          600: '#3B6D11',
          800: '#27500A',
          900: '#173404',
        },
        'ng-amber': {
          50: '#FAEEDA',
          400: '#EF9F27',
          600: '#854F0B',
          800: '#633806',
        },
        'ng-red': {
          50: '#FCEBEB',
          400: '#E24B4A',
          600: '#A32D2D',
          800: '#791F1F',
        },
        'ng-gray': {
          50: '#F8F7F4',
          100: '#F1EFE8',
          200: '#D3D1C7',
          400: '#888780',
          600: '#5F5E5A',
          900: '#1A1917',
        },
        football_club_platform: {
          blue: '#2563eb',
          yellow: '#eab308',
        },
      },
    },
  },
  plugins: [],
}
export default config
