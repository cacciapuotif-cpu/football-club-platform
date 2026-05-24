import * as SecureStore from 'expo-secure-store'
import { Platform } from 'react-native'

import type { MobileSession } from './contracts'

const SESSION_STORAGE_KEY = 'nextgoal.mobile.session'

type WebStorageLike = {
  getItem: (key: string) => string | null
  setItem: (key: string, value: string) => void
  removeItem: (key: string) => void
}

let memorySession: MobileSession | null = null

function getWebStorage(): WebStorageLike | null {
  if (Platform.OS !== 'web') {
    return null
  }

  const maybeStorage = (globalThis as { localStorage?: WebStorageLike }).localStorage
  return maybeStorage ?? null
}

export async function loadStoredSession() {
  const webStorage = getWebStorage()
  if (webStorage) {
    const raw = webStorage.getItem(SESSION_STORAGE_KEY)
    return raw ? (JSON.parse(raw) as MobileSession) : null
  }

  if (await SecureStore.isAvailableAsync()) {
    const raw = await SecureStore.getItemAsync(SESSION_STORAGE_KEY)
    return raw ? (JSON.parse(raw) as MobileSession) : null
  }

  return memorySession
}

export async function saveStoredSession(session: MobileSession) {
  const serialized = JSON.stringify(session)
  memorySession = session

  const webStorage = getWebStorage()
  if (webStorage) {
    webStorage.setItem(SESSION_STORAGE_KEY, serialized)
    return
  }

  if (await SecureStore.isAvailableAsync()) {
    await SecureStore.setItemAsync(SESSION_STORAGE_KEY, serialized)
  }
}

export async function clearStoredSession() {
  memorySession = null

  const webStorage = getWebStorage()
  if (webStorage) {
    webStorage.removeItem(SESSION_STORAGE_KEY)
    return
  }

  if (await SecureStore.isAvailableAsync()) {
    await SecureStore.deleteItemAsync(SESSION_STORAGE_KEY)
  }
}
