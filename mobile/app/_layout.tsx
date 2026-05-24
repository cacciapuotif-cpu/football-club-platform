import { Stack, useRouter, useSegments } from 'expo-router'
import { useEffect } from 'react'
import { ActivityIndicator, StyleSheet, View } from 'react-native'

import { SessionProvider, useSession } from '../src/lib/session'
import { colors } from '../src/theme/tokens'

function AuthenticatedStack() {
  const { status } = useSession()
  const router = useRouter()
  const segments = useSegments()
  const rootSegment = segments[0] ?? ''

  useEffect(() => {
    if (status === 'loading') {
      return
    }

    const inLogin = rootSegment === 'login'
    if (status === 'unauthenticated' && !inLogin) {
      router.replace('/login')
      return
    }

    if (status === 'authenticated' && (rootSegment === '' || inLogin)) {
      router.replace('/(tabs)/dashboard')
    }
  }, [rootSegment, router, status])

  if (status === 'loading') {
    return (
      <View style={styles.loadingScreen}>
        <ActivityIndicator size="large" color={colors.green[700]} />
      </View>
    )
  }

  return (
    <Stack
      screenOptions={{
        headerShown: false,
      }}
    />
  )
}

export default function RootLayout() {
  return (
    <SessionProvider>
      <AuthenticatedStack />
    </SessionProvider>
  )
}

const styles = StyleSheet.create({
  loadingScreen: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: colors.gray[50],
  },
})
