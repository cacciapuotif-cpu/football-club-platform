'use client'

import { Suspense } from 'react'
import { I18nProvider } from '@/lib/i18n/I18nProvider'
import { ThemeProvider } from '@/lib/theme/ThemeProvider'
import { AuthProvider } from '@/lib/auth/AuthProvider'

type ProvidersProps = {
  locale: string
  tenant: string
  children: React.ReactNode
}

export default function Providers({ locale, tenant, children }: ProvidersProps) {
  return (
    <ThemeProvider tenant={tenant}>
      <I18nProvider locale={locale}>
        <Suspense fallback={null}>
          <AuthProvider>{children}</AuthProvider>
        </Suspense>
      </I18nProvider>
    </ThemeProvider>
  )
}

