/**
 * Build version tracking per diagnostica
 */

import { API_URL } from './api'

export const BUILD_TAG = process.env.NEXT_PUBLIC_BUILD_TAG || 'dev-unknown'

export function logVersionInfo(component: string) {
  console.info(`[${component}] Build: ${BUILD_TAG}, API: ${API_URL}`)
}
