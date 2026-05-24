import type { Metadata } from 'next'
import './globals.css'
import Navbar from '@/components/Navbar'
import { MobileTopbar } from '@/components/MobileTopbar'
import Providers from './providers'

export const metadata: Metadata = {
  title: 'NextGoal — Football Club Platform',
  description: 'Gestionale per società di calcio NextGoal',
}

const defaultLocale = process.env.NEXT_PUBLIC_DEFAULT_LOCALE ?? 'it'
const defaultTenant = process.env.NEXT_PUBLIC_TENANT ?? 'demo-fc'

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang={defaultLocale}>
      <head>
        <meta httpEquiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
        <meta httpEquiv="Pragma" content="no-cache" />
        <meta httpEquiv="Expires" content="0" />
        <link
          href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Fira+Code:wght@400;500&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>
        <Providers locale={defaultLocale} tenant={defaultTenant}>
          <div className="app-shell">
            <MobileTopbar />
            <Navbar />
            <div className="content-wrapper">
              <main className="ng-main min-h-screen">{children}</main>
            </div>
          </div>
        </Providers>
      </body>
    </html>
  )
}
